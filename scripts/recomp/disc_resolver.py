#!/usr/bin/env python3
"""Shared disc resolution for reZEROP scripts and tools.

A disc is either an ISO9660 image file (a UMD dump, read in place) or a folder
containing PSP_GAME/. Resolution rule for an input path P (matching the C++
IdentifyGameDirectory):
1. If P is a file, P is a disc image.
2. If P/PSP_GAME/PARAM.SFO exists, P is a disc folder.
3. Otherwise P is a collection folder of discs:
   - Its *.iso files and its immediate subfolders holding PSP_GAME/PARAM.SFO are discs.
   - Unreadable images and folders without PARAM.SFO are skipped quietly.
   - The disc whose DISC_ID is registered in variants.json is the main disc.
   - With allow_unregistered=True (first registration), a collection holding
     exactly one disc resolves to it even when it is not registered yet.
   - Otherwise zero or several main discs raise DiscResolutionError.
4. Other discs found in the collection folder are returned as link-disc candidates.

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import shutil
import struct
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_VARIANTS_JSON = REPO_ROOT / "src" / "game" / "zerop" / "recomp" / "variants.json"
DEFAULT_STAGE_DIR = REPO_ROOT / "build" / "lift-input"
EXECUTABLE_NAMES = ("BOOT.BIN", "EBOOT.BIN")


class DiscResolutionError(Exception):
    """Raised when an input path cannot be resolved to a unique main disc."""


# ---------------------------------------------------------------------------
# PARAM.SFO
# ---------------------------------------------------------------------------

def parse_sfo(data: bytes) -> dict[str, str | int]:
    if len(data) < 20 or data[:4] != b"\x00PSF":
        raise ValueError("Invalid SFO magic")

    _, _, key_offset, data_offset, num_entries = struct.unpack_from("<4sIIII", data, 0)
    entries: dict[str, str | int] = {}

    entry_struct = struct.Struct("<HHIII")
    for i in range(num_entries):
        k_off, fmt, d_len, _, d_off = entry_struct.unpack_from(data, 20 + i * entry_struct.size)
        k_start = key_offset + k_off
        k_end = data.find(b"\x00", k_start)
        key = data[k_start:k_end].decode("utf-8", errors="replace")

        v_start = data_offset + d_off
        if fmt == 0x0204:  # UTF-8 string
            val_bytes = data[v_start : v_start + d_len].rstrip(b"\x00")
            entries[key] = val_bytes.decode("utf-8", errors="replace")
        elif fmt == 0x0404:  # 32-bit uint
            entries[key] = struct.unpack_from("<I", data, v_start)[0]
        else:
            entries[key] = data[v_start : v_start + d_len]

    return entries


def normalize_disc_id(disc_id: str) -> str:
    return disc_id.replace("-", "").strip().upper()


# ---------------------------------------------------------------------------
# ISO9660 (ECMA-119): primary volume descriptor at sector 16, directory records
# that never cross a logical block, ";1" version suffixes.
# ---------------------------------------------------------------------------

class IsoImage:
    def __init__(self, path: Path):
        self.path = path
        self.size = path.stat().st_size
        self._files: dict[str, tuple[int, int, bool]] = {}  # UPPER path -> (lba, size, is_dir)
        with open(path, "rb") as f:
            f.seek(16 * 2048)
            pvd = f.read(2048)
            if len(pvd) < 2048 or pvd[0] != 1 or pvd[1:6] != b"CD001":
                raise ValueError(f"{path}: not an ISO9660 image")
            self.block = struct.unpack_from("<H", pvd, 128)[0] or 2048
            root_lba, root_size = struct.unpack_from("<I", pvd, 158)[0], struct.unpack_from("<I", pvd, 166)[0]
            self._files[""] = (root_lba, root_size, True)
            self._walk(f, "", root_lba, root_size, 0)

    def _walk(self, f, key: str, lba: int, size: int, depth: int) -> None:
        if depth > 64:
            raise ValueError(f"{self.path}: directory tree too deep")
        f.seek(lba * self.block)
        data = f.read(size)
        pos = 0
        while pos < len(data):
            rec_len = data[pos]
            if rec_len == 0:
                pos = (pos // self.block + 1) * self.block
                continue
            rec = data[pos : pos + rec_len]
            pos += rec_len
            if len(rec) < 34:
                raise ValueError(f"{self.path}: malformed directory record")
            name_len = rec[32]
            raw = rec[33 : 33 + name_len]
            if raw in (b"\x00", b"\x01"):
                continue
            name = raw.decode("ascii", errors="replace").split(";")[0].rstrip(".")
            if not name or "/" in name or "\\" in name:
                continue
            child_lba = struct.unpack_from("<I", rec, 2)[0]
            child_size = struct.unpack_from("<I", rec, 10)[0]
            is_dir = bool(rec[25] & 0x02)
            child_key = f"{key}/{name.upper()}" if key else name.upper()
            if child_key in self._files:
                continue
            self._files[child_key] = (child_lba, child_size, is_dir)
            if is_dir:
                self._walk(f, child_key, child_lba, child_size, depth + 1)

    @staticmethod
    def _key(rel: str) -> str:
        return "/".join(p.upper() for p in rel.replace("\\", "/").split("/") if p)

    def is_file(self, rel: str) -> bool:
        entry = self._files.get(self._key(rel))
        return entry is not None and not entry[2]

    def read(self, rel: str) -> bytes:
        entry = self._files.get(self._key(rel))
        if entry is None or entry[2]:
            raise FileNotFoundError(f"{rel} not found in {self.path}")
        lba, size, _ = entry
        with open(self.path, "rb") as f:
            f.seek(lba * self.block)
            data = f.read(size)
        if len(data) != size:
            raise ValueError(f"{self.path}: {rel} extends past the end of the image")
        return data


# ---------------------------------------------------------------------------
# Discs
# ---------------------------------------------------------------------------

class Disc:
    """A disc image file or a disc folder, read through the same interface."""

    def __init__(self, path: Path):
        self.path = path
        self.is_image = path.is_file()
        self._iso = IsoImage(path) if self.is_image else None

    def is_file(self, rel: str) -> bool:
        if self._iso is not None:
            return self._iso.is_file(rel)
        return (self.path / rel).is_file()

    def read(self, rel: str) -> bytes:
        if self._iso is not None:
            return self._iso.read(rel)
        return (self.path / rel).read_bytes()

    def param_sfo(self) -> dict[str, str | int]:
        return parse_sfo(self.read("PSP_GAME/PARAM.SFO"))

    def disc_id(self) -> str:
        return str(self.param_sfo().get("DISC_ID", "")).strip()

    def executable_name(self) -> str:
        """The executable registered in variants.json: BOOT.BIN, else EBOOT.BIN."""
        for name in EXECUTABLE_NAMES:
            if self.is_file(f"PSP_GAME/SYSDIR/{name}"):
                return name
        raise FileNotFoundError(f"Neither BOOT.BIN nor EBOOT.BIN found in {self.path} PSP_GAME/SYSDIR")

    def stage(self, rel: str, stage_dir: Path = DEFAULT_STAGE_DIR) -> Path:
        """A host file path for `rel`: the file itself on a folder disc, or a
        copy under stage_dir/<DISC_ID>/ for an image (for tools such as
        allegrexrecomp that need a path). The copy lives in build/, never in git."""
        if not self.is_image:
            return self.path / rel
        target = stage_dir / normalize_disc_id(self.disc_id()) / Path(rel).name
        data = self.read(rel)
        if not (target.is_file() and target.stat().st_size == len(data) and target.read_bytes() == data):
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_suffix(target.suffix + ".tmp")
            tmp.write_bytes(data)
            shutil.move(str(tmp), str(target))
        return target

    def __str__(self) -> str:
        return str(self.path)


def load_registered_disc_ids(variants_path: Path = DEFAULT_VARIANTS_JSON) -> set[str]:
    if not variants_path.is_file():
        return set()
    try:
        with open(variants_path, "r", encoding="utf-8") as f:
            variants = json.load(f)
    except Exception:
        return set()
    ids: set[str] = set()
    if isinstance(variants, list):
        for entry in variants:
            if isinstance(entry, dict) and entry.get("disc_id"):
                ids.add(normalize_disc_id(str(entry["disc_id"])))
    return ids


def resolve_main_disc(
    input_path: Path,
    variants_path: Path = DEFAULT_VARIANTS_JSON,
    allow_unregistered: bool = False,
) -> tuple[Disc, list[tuple[str, Disc]]]:
    """Resolve input_path to (main_disc, [(disc_id, disc), ...] extra_discs)."""
    path = input_path.resolve()
    if not path.exists():
        raise DiscResolutionError(f"Path not found: {path}")

    # Rules 1 and 2: a disc image or a disc folder.
    if path.is_file() or (path / "PSP_GAME" / "PARAM.SFO").is_file():
        try:
            disc = Disc(path)
            disc.param_sfo()
        except (ValueError, OSError) as e:
            raise DiscResolutionError(f"Cannot read disc {path}: {e}") from e
        return disc, []

    # Rule 3: a collection folder of images and disc folders.
    registered_ids = load_registered_disc_ids(variants_path)
    discs: list[tuple[str, Disc]] = []
    try:
        entries = sorted(path.iterdir(), key=lambda p: p.name)
    except OSError as e:
        raise DiscResolutionError(f"Failed to scan directory {path}: {e}") from e

    for entry in entries:
        try:
            if entry.is_file() and entry.suffix.lower() == ".iso":
                disc = Disc(entry)
            elif entry.is_dir() and (entry / "PSP_GAME" / "PARAM.SFO").is_file():
                disc = Disc(entry)
            else:
                continue
            disc_id = disc.disc_id()
        except Exception:
            continue
        if disc_id:
            discs.append((disc_id, disc))

    matched = [(d_id, d) for d_id, d in discs if normalize_disc_id(d_id) in registered_ids]
    if not matched and allow_unregistered and len(discs) == 1:
        matched = discs
    extra_discs = [(d_id, d) for d_id, d in discs if all(d is not m for _, m in matched)]

    if len(matched) == 1:
        return matched[0][1], extra_discs

    if len(matched) > 1:
        desc = ", ".join(f"{did} ({d})" for did, d in matched)
        raise DiscResolutionError(
            f"Multiple registered main discs found in {path}: {desc}; "
            f"keep a single main disc in {path} or pass a specific disc (ISO file or folder) directly"
        )

    found_desc = ", ".join(d_id for d_id, _ in discs) if discs else "none"
    raise DiscResolutionError(
        f"No registered main disc found in {path} (found discs: {found_desc}; "
        f"expected a registered {path}/<name>.iso or {path}/<DISC_ID>/PSP_GAME/PARAM.SFO)"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Resolve the main disc from a disc image, a disc folder or a collection folder.")
    parser.add_argument("path", nargs="?", default="roms", help="Disc image, disc folder or collection folder (default: roms)")
    parser.add_argument("--variants", default=str(DEFAULT_VARIANTS_JSON), help="Path to variants.json")
    parser.add_argument("--print-exe", action="store_true",
                        help="Print a host path of the main disc's executable (staged from an image if needed)")
    parser.add_argument("--stage-dir", default=str(DEFAULT_STAGE_DIR), help="Where executables from images are staged")
    parser.add_argument("--quiet", action="store_true", help="Suppress error messages on stderr")
    args = parser.parse_args()

    try:
        disc, _ = resolve_main_disc(Path(args.path), Path(args.variants))
        if args.print_exe:
            print(disc.stage(f"PSP_GAME/SYSDIR/{disc.executable_name()}", Path(args.stage_dir)))
        else:
            print(disc.path)
    except (DiscResolutionError, FileNotFoundError, ValueError, OSError) as e:
        if not args.quiet:
            print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
