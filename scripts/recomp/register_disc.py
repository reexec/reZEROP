#!/usr/bin/env python3
"""Register a disc dump (ISO image or disc folder) into src/game/zerop/recomp/variants.json."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from disc_resolver import DEFAULT_VARIANTS_JSON, DiscResolutionError, resolve_main_disc

VARIANTS_JSON = DEFAULT_VARIANTS_JSON


def main():
    parser = argparse.ArgumentParser(description="Register disc dump into variants.json")
    parser.add_argument(
        "game_path",
        nargs="?",
        default="roms",
        help="Disc image (.iso), disc folder, or collection folder (default: roms)",
    )
    args = parser.parse_args()

    try:
        # The first registration may find the only disc of a collection unregistered.
        disc, extra_discs = resolve_main_disc(Path(args.game_path), VARIANTS_JSON, allow_unregistered=True)
    except DiscResolutionError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    for extra_id, extra_disc in extra_discs:
        print(f"Link disc candidate: {extra_id} ({extra_disc})")

    try:
        sfo = disc.param_sfo()
    except Exception as e:
        print(f"Error: Failed to parse PARAM.SFO in {disc}: {e}", file=sys.stderr)
        sys.exit(1)

    disc_id = str(sfo.get("DISC_ID", "")).strip()
    disc_version = str(sfo.get("DISC_VERSION", "")).strip()
    title = str(sfo.get("TITLE", "")).strip()

    # Candidate executable: BOOT.BIN, else EBOOT.BIN (read in place from an image)
    try:
        exe_name = disc.executable_name()
        exe_bytes = disc.read(f"PSP_GAME/SYSDIR/{exe_name}")
    except (FileNotFoundError, ValueError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    sha1 = hashlib.sha1(exe_bytes).hexdigest()
    size = len(exe_bytes)

    print(f"Disc Identity Found:")
    print(f"  Title:       {title}")
    print(f"  Disc ID:     {disc_id}")
    print(f"  Version:     {disc_version}")
    print(f"  Executable:  {exe_name} ({size} bytes)")
    print(f"  SHA-1:       {sha1}")

    # Load existing variants
    variants = []
    if VARIANTS_JSON.is_file():
        try:
            with open(VARIANTS_JSON, "r", encoding="utf-8") as f:
                variants = json.load(f)
        except Exception:
            variants = []

    # Check if already registered
    for v in variants:
        if v.get("disc_id") == disc_id and v.get("disc_version") == disc_version and v.get("sha1") == sha1:
            print(f"\nVariant is already registered in {VARIANTS_JSON}")
            return

    new_variant = {
        "disc_id": disc_id,
        "disc_version": disc_version,
        "title": title,
        "executable": exe_name,
        "sha1": sha1,
        "size": size,
    }
    variants.append(new_variant)

    VARIANTS_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(VARIANTS_JSON, "w", encoding="utf-8") as f:
        json.dump(variants, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"\nSuccessfully registered new variant into {VARIANTS_JSON}")

if __name__ == "__main__":
    main()
