#include "rezerop/zerop_profile.h"

#include <repsp/module/iso9660.h>
#include <repsp/module/param_sfo.h>
#include <repsp/runtime/sha1.h>

#include <algorithm>
#include <cctype>
#include <fstream>
#include <iomanip>
#include <sstream>

namespace rezerop
{

namespace
{

std::string ToHex(const uint8_t* data, size_t length)
{
    std::ostringstream oss;
    oss << std::hex << std::setfill('0');
    for (size_t i = 0; i < length; ++i)
    {
        oss << std::setw(2) << static_cast<int>(data[i]);
    }
    return oss.str();
}

// Simple JSON string unescaper
std::string ParseJsonString(const std::string& input, size_t& pos)
{
    if (pos >= input.size() || input[pos] != '"')
    {
        return "";
    }
    ++pos; // skip opening quote
    std::string result;
    while (pos < input.size())
    {
        char c = input[pos++];
        if (c == '"')
        {
            return result;
        }
        if (c == '\\' && pos < input.size())
        {
            char esc = input[pos++];
            if (esc == '"' || esc == '\\' || esc == '/')
            {
                result.push_back(esc);
            }
            else if (esc == 'n')
            {
                result.push_back('\n');
            }
            else if (esc == 'r')
            {
                result.push_back('\r');
            }
            else if (esc == 't')
            {
                result.push_back('\t');
            }
            else
            {
                result.push_back(esc);
            }
        }
        else
        {
            result.push_back(c);
        }
    }
    return result;
}

void SkipWhitespace(const std::string& input, size_t& pos)
{
    while (pos < input.size() &&
           (std::isspace(static_cast<unsigned char>(input[pos])) != 0 || input[pos] == ',' || input[pos] == ':'))
    {
        ++pos;
    }
}

std::string NormalizeDiscId(const std::string& disc_id)
{
    // Disc ID in PARAM.SFO may omit hyphen (e.g. ULKS46146 vs ULKS-46146).
    std::string norm;
    norm.reserve(disc_id.size());
    for (char c : disc_id)
    {
        if (c != '-')
        {
            norm.push_back(static_cast<char>(std::toupper(static_cast<unsigned char>(c))));
        }
    }
    return norm;
}

bool HasVariantWithDiscId(const std::vector<Variant>& variants, const std::string& disc_id)
{
    const std::string norm = NormalizeDiscId(disc_id);
    if (norm.empty())
    {
        return false;
    }
    for (const auto& v : variants)
    {
        if (NormalizeDiscId(v.disc_id) == norm)
        {
            return true;
        }
    }
    return false;
}

bool IsIsoFile(const std::filesystem::path& path)
{
    std::string ext = path.extension().string();
    for (char& c : ext)
    {
        c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    }
    std::error_code ec;
    return ext == ".iso" && std::filesystem::is_regular_file(path, ec);
}

bool ReadHostFile(const std::filesystem::path& path, std::vector<uint8_t>& out)
{
    std::ifstream file(path, std::ios::binary);
    if (!file.is_open())
    {
        return false;
    }
    out.assign(std::istreambuf_iterator<char>(file), std::istreambuf_iterator<char>());
    return true;
}

IdentifyResult IdentifySingleDisc(const std::filesystem::path& disc_path,
                                  const std::vector<Variant>& variants)
{
    IdentifyResult res;
    res.disc_path = disc_path;

    std::error_code ec;
    const bool is_image = std::filesystem::is_regular_file(disc_path, ec);
    std::shared_ptr<repsp::module::IsoImage> image;
    if (is_image)
    {
        std::string error;
        image = repsp::module::IsoImage::Open(disc_path, &error);
        if (image == nullptr)
        {
            res.status = IdentifyStatus::MissingParamSfo;
            res.message = "Not a readable ISO9660 disc image: " + disc_path.string() + " (" + error + ")";
            return res;
        }
    }
    auto read = [&](const std::string& rel, std::vector<uint8_t>& out) -> bool
    {
        return image != nullptr ? image->ReadWholeFile(rel, &out) : ReadHostFile(disc_path / rel, out);
    };
    auto exists = [&](const std::string& rel) -> bool
    {
        if (image != nullptr)
        {
            const auto entry = image->Find(rel);
            return entry.has_value() && !entry->is_dir;
        }
        std::error_code file_ec;
        return std::filesystem::is_regular_file(disc_path / rel, file_ec);
    };

    if (!exists("PSP_GAME/PARAM.SFO"))
    {
        res.status = IdentifyStatus::MissingParamSfo;
        res.message = "PARAM.SFO not found in: " + disc_path.string();
        return res;
    }

    std::vector<uint8_t> sfo_bytes;
    if (!read("PSP_GAME/PARAM.SFO", sfo_bytes))
    {
        res.status = IdentifyStatus::InvalidParamSfo;
        res.message = "Failed to read PARAM.SFO in: " + disc_path.string();
        return res;
    }
    auto sfo_opt = repsp::module::ParamSfo::Parse(sfo_bytes.data(), sfo_bytes.size());
    if (!sfo_opt.has_value())
    {
        res.status = IdentifyStatus::InvalidParamSfo;
        res.message = "Failed to parse PARAM.SFO (invalid SFO format)";
        return res;
    }

    res.disc_id = sfo_opt->GetString("DISC_ID").value_or("");
    res.disc_version = sfo_opt->GetString("DISC_VERSION").value_or("");
    res.title = sfo_opt->GetString("TITLE").value_or("");

    // Identify executable candidate: prefer BOOT.BIN, fallback to EBOOT.BIN
    if (exists("PSP_GAME/SYSDIR/BOOT.BIN"))
    {
        res.executable_name = "BOOT.BIN";
    }
    else if (exists("PSP_GAME/SYSDIR/EBOOT.BIN"))
    {
        res.executable_name = "EBOOT.BIN";
    }
    else
    {
        res.status = IdentifyStatus::MissingExecutable;
        res.message = "Neither BOOT.BIN nor EBOOT.BIN found in PSP_GAME/SYSDIR";
        return res;
    }

    std::vector<uint8_t> exe_bytes;
    if (!read("PSP_GAME/SYSDIR/" + res.executable_name, exe_bytes))
    {
        res.status = IdentifyStatus::MissingExecutable;
        res.message = "Failed to read executable: PSP_GAME/SYSDIR/" + res.executable_name;
        return res;
    }
    res.executable_size = exe_bytes.size();

    uint8_t digest[20];
    repsp::runtime::ComputeSha1(exe_bytes.data(), exe_bytes.size(), digest);
    res.executable_sha1 = ToHex(digest, sizeof(digest));

    const Variant* matched = FindVariant(variants, res.disc_id, res.disc_version, res.executable_sha1);
    if (matched != nullptr)
    {
        res.status = IdentifyStatus::Success;
        res.matched_variant = matched;
        res.message = "Successfully identified: " + res.title + " (" + res.disc_id + " v" + res.disc_version + ")";
    }
    else
    {
        res.status = IdentifyStatus::UnregisteredVariant;
        res.message = "Unregistered variant: DISC_ID=" + res.disc_id +
                      ", DISC_VERSION=" + res.disc_version +
                      ", SHA1=" + res.executable_sha1;
    }

    return res;
}

} // namespace

bool LoadVariantsFromString(const std::string& json_str, std::vector<Variant>& out_variants)
{
    out_variants.clear();
    size_t pos = 0;

    // Search for array opening '['
    while (pos < json_str.size() && json_str[pos] != '[')
    {
        ++pos;
    }
    if (pos >= json_str.size())
    {
        return false;
    }
    ++pos; // skip '['

    while (pos < json_str.size())
    {
        SkipWhitespace(json_str, pos);
        if (pos >= json_str.size() || json_str[pos] == ']')
        {
            break;
        }

        if (json_str[pos] == '{')
        {
            ++pos; // skip '{'
            Variant v;
            while (pos < json_str.size())
            {
                SkipWhitespace(json_str, pos);
                if (pos >= json_str.size() || json_str[pos] == '}')
                {
                    if (pos < json_str.size())
                    {
                        ++pos;
                    }
                    break;
                }

                if (json_str[pos] == '"')
                {
                    std::string key = ParseJsonString(json_str, pos);
                    SkipWhitespace(json_str, pos);

                    if (pos < json_str.size() && json_str[pos] == '"')
                    {
                        std::string val = ParseJsonString(json_str, pos);
                        if (key == "disc_id")
                        {
                            v.disc_id = val;
                        }
                        else if (key == "disc_version")
                        {
                            v.disc_version = val;
                        }
                        else if (key == "title")
                        {
                            v.title = val;
                        }
                        else if (key == "executable")
                        {
                            v.executable = val;
                        }
                        else if (key == "sha1")
                        {
                            v.sha1 = val;
                        }
                    }
                    else if (pos < json_str.size() && (std::isdigit(static_cast<unsigned char>(json_str[pos])) != 0))
                    {
                        size_t num_start = pos;
                        while (pos < json_str.size() && (std::isdigit(static_cast<unsigned char>(json_str[pos])) != 0))
                        {
                            ++pos;
                        }
                        size_t num = std::stoull(json_str.substr(num_start, pos - num_start));
                        if (key == "size")
                        {
                            v.size = num;
                        }
                    }
                }
                else
                {
                    ++pos;
                }
            }
            if (!v.disc_id.empty() && !v.sha1.empty())
            {
                out_variants.push_back(v);
            }
        }
        else
        {
            ++pos;
        }
    }

    return true;
}

bool LoadVariants(const std::filesystem::path& json_path, std::vector<Variant>& out_variants)
{
    if (!std::filesystem::exists(json_path))
    {
        return false;
    }
    std::ifstream file(json_path, std::ios::binary);
    if (!file.is_open())
    {
        return false;
    }
    std::string content((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
    return LoadVariantsFromString(content, out_variants);
}

const Variant* FindVariant(const std::vector<Variant>& variants,
                           const std::string& disc_id,
                           const std::string& disc_version,
                           const std::string& sha1)
{
    const std::string norm_id = NormalizeDiscId(disc_id);

    for (const auto& v : variants)
    {
        if (norm_id == NormalizeDiscId(v.disc_id) &&
            disc_version == v.disc_version &&
            sha1 == v.sha1)
        {
            return &v;
        }
    }
    return nullptr;
}

bool ReadDiscFile(const std::filesystem::path& disc_path, const std::string& relative_path,
                  std::vector<uint8_t>& out)
{
    std::error_code ec;
    if (std::filesystem::is_regular_file(disc_path, ec))
    {
        auto image = repsp::module::IsoImage::Open(disc_path);
        return image != nullptr && image->ReadWholeFile(relative_path, &out);
    }
    return ReadHostFile(disc_path / relative_path, out);
}

IdentifyResult IdentifyGameDirectory(const std::filesystem::path& game_path,
                                     const std::vector<Variant>& variants)
{
    IdentifyResult res;

    std::error_code ec;
    if (!std::filesystem::exists(game_path, ec))
    {
        res.status = IdentifyStatus::MissingDirectory;
        res.message = "Game path does not exist: " + game_path.string();
        return res;
    }

    // Rule 1: a file is a disc image. Rule 2: a folder with PSP_GAME/PARAM.SFO is a disc folder.
    if (std::filesystem::is_regular_file(game_path, ec) ||
        std::filesystem::exists(game_path / "PSP_GAME" / "PARAM.SFO", ec))
    {
        return IdentifySingleDisc(game_path, variants);
    }

    // Rule 3: otherwise game_path is a collection folder. Its *.iso files and
    // its subfolders holding PSP_GAME/PARAM.SFO are discs; anything else,
    // including unreadable images, is skipped quietly.
    std::vector<std::filesystem::path> candidates;
    std::filesystem::directory_iterator it(
        game_path, std::filesystem::directory_options::skip_permission_denied, ec);
    if (!ec)
    {
        std::filesystem::directory_iterator end;
        for (; it != end; it.increment(ec))
        {
            if (ec)
            {
                ec.clear();
                continue;
            }
            std::error_code entry_ec;
            const auto& p = it->path();
            if (IsIsoFile(p) ||
                (it->is_directory(entry_ec) && !entry_ec &&
                 std::filesystem::is_regular_file(p / "PSP_GAME" / "PARAM.SFO", entry_ec)))
            {
                candidates.push_back(p);
            }
        }
    }
    std::sort(candidates.begin(), candidates.end());

    std::vector<IdentifyResult> matched_discs;
    std::vector<ExtraDisc> extra_discs;
    std::vector<std::string> found_disc_ids;

    for (const auto& candidate : candidates)
    {
        std::vector<uint8_t> sfo_bytes;
        if (!ReadDiscFile(candidate, "PSP_GAME/PARAM.SFO", sfo_bytes))
        {
            continue;
        }
        auto sfo_opt = repsp::module::ParamSfo::Parse(sfo_bytes.data(), sfo_bytes.size());
        if (!sfo_opt.has_value())
        {
            continue;
        }

        const std::string sub_disc_id = sfo_opt->GetString("DISC_ID").value_or("");
        const std::string sub_title = sfo_opt->GetString("TITLE").value_or("");
        if (sub_disc_id.empty())
        {
            continue;
        }
        found_disc_ids.push_back(sub_disc_id);

        if (HasVariantWithDiscId(variants, sub_disc_id))
        {
            IdentifyResult sub_res = IdentifySingleDisc(candidate, variants);
            if (sub_res.status == IdentifyStatus::Success)
            {
                matched_discs.push_back(std::move(sub_res));
                continue;
            }
        }
        extra_discs.push_back(ExtraDisc{sub_disc_id, candidate, sub_title});
    }

    if (matched_discs.size() == 1u)
    {
        matched_discs[0].extra_discs = std::move(extra_discs);
        return matched_discs[0];
    }

    if (matched_discs.size() > 1u)
    {
        std::ostringstream oss;
        oss << "Multiple registered main discs found in " << game_path.string() << ": ";
        for (size_t i = 0; i < matched_discs.size(); ++i)
        {
            if (i > 0u)
            {
                oss << ", ";
            }
            oss << matched_discs[i].disc_id << " (" << matched_discs[i].disc_path.string() << ")";
        }
        oss << "; keep a single main disc in " << game_path.string()
            << " or pass a specific disc (ISO file or folder) directly";
        res.status = IdentifyStatus::AmbiguousDiscDirectory;
        res.message = oss.str();
        return res;
    }

    std::ostringstream oss;
    oss << "No registered main disc found in " << game_path.string() << " (found discs: ";
    if (found_disc_ids.empty())
    {
        oss << "none";
    }
    else
    {
        for (size_t i = 0; i < found_disc_ids.size(); ++i)
        {
            if (i > 0u)
            {
                oss << ", ";
            }
            oss << found_disc_ids[i];
        }
    }
    oss << "; expected a registered " << game_path.string() << "/<name>.iso or "
        << game_path.string() << "/<DISC_ID>/PSP_GAME/PARAM.SFO)";
    res.status = IdentifyStatus::MissingParamSfo;
    res.message = oss.str();
    return res;
}

} // namespace rezerop
