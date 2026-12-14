#ifndef REZEROP_ZEROP_PROFILE_H
#define REZEROP_ZEROP_PROFILE_H

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <optional>
#include <string>
#include <vector>

namespace rezerop
{

constexpr const char* kTitleName = "Pump It Up Zero Portable";
constexpr const char* kExpectedDiscId = "ULKS-46146";
constexpr const char* kExpectedParamSfoDiscId = "ULKS46146";
constexpr const char* kExpectedDiscVersion = "1.04";

struct Variant
{
    std::string disc_id;
    std::string disc_version;
    std::string title;
    std::string executable;
    std::string sha1;
    size_t size{0};
};

enum class IdentifyStatus
{
    Success = 0,
    MissingDirectory = 1,
    MissingParamSfo = 2,
    InvalidParamSfo = 3,
    MissingExecutable = 4,
    UnregisteredVariant = 5,
    AmbiguousDiscDirectory = 6,
};

struct ExtraDisc
{
    std::string disc_id;
    std::filesystem::path path;
    std::string title;
};

struct IdentifyResult
{
    IdentifyStatus status{IdentifyStatus::MissingDirectory};
    std::string message;
    // The main disc: an ISO9660 image file, or a folder containing PSP_GAME/.
    std::filesystem::path disc_path;
    std::vector<ExtraDisc> extra_discs;
    std::string disc_id;
    std::string disc_version;
    std::string title;
    std::string executable_name;
    std::string executable_sha1;
    size_t executable_size{0};
    const Variant* matched_variant{nullptr};
};

bool LoadVariants(const std::filesystem::path& json_path, std::vector<Variant>& out_variants);
bool LoadVariantsFromString(const std::string& json_str, std::vector<Variant>& out_variants);
const Variant* FindVariant(const std::vector<Variant>& variants,
                           const std::string& disc_id,
                           const std::string& disc_version,
                           const std::string& sha1);
// game_path is a disc image (.iso), a disc folder, or a collection folder of
// images and disc folders (the main disc is the one registered in variants).
IdentifyResult IdentifyGameDirectory(const std::filesystem::path& game_path,
                                     const std::vector<Variant>& variants);

// Reads a file of a disc (an image or a folder), e.g. "PSP_GAME/PARAM.SFO".
bool ReadDiscFile(const std::filesystem::path& disc_path, const std::string& relative_path,
                  std::vector<uint8_t>& out);

} // namespace rezerop

#endif // REZEROP_ZEROP_PROFILE_H
