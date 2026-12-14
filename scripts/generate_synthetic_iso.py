#!/usr/bin/env python3
"""Generate a small synthetic ISO9660 (ECMA-119) disc image for testing.

The image holds PSP_GAME/PARAM.SFO (synthetic values) and a dummy
PSP_GAME/SYSDIR/BOOT.BIN, laid out like a UMD (2048-byte logical blocks).
No game data is involved.
"""

import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_synthetic_sfo import build_sfo  # noqa: E402

SECTOR = 2048


def both16(v: int) -> bytes:
    return struct.pack("<H", v) + struct.pack(">H", v)


def both32(v: int) -> bytes:
    return struct.pack("<I", v) + struct.pack(">I", v)


def dir_record(name: bytes, lba: int, size: int, is_dir: bool) -> bytes:
    length = 33 + len(name)
    if length % 2:
        length += 1
    rec = bytearray(length)
    rec[0] = length
    rec[2:10] = both32(lba)
    rec[10:18] = both32(size)
    rec[25] = 0x02 if is_dir else 0x00
    rec[28:32] = both16(1)
    rec[32] = len(name)
    rec[33 : 33 + len(name)] = name
    return bytes(rec)


def directory(self_lba: int, parent_lba: int, entries: list[tuple[bytes, int, int, bool]]) -> bytes:
    data = dir_record(b"\x00", self_lba, SECTOR, True) + dir_record(b"\x01", parent_lba, SECTOR, True)
    for name, lba, size, is_dir in entries:
        data += dir_record(name if is_dir else name + b";1", lba, size, is_dir)
    assert len(data) <= SECTOR
    return data


def build_iso(sfo: bytes, boot: bytes, volume_id: str) -> bytes:
    # Sectors: 16 PVD, 17 terminator, 18 root, 19 PSP_GAME, 20 SYSDIR, 21 PARAM.SFO, 22.. BOOT.BIN
    boot_lba = 22
    total = boot_lba + (len(boot) + SECTOR - 1) // SECTOR
    img = bytearray(total * SECTOR)

    pvd = bytearray(SECTOR)
    pvd[0] = 1
    pvd[1:6] = b"CD001"
    pvd[6] = 1
    pvd[40:72] = volume_id.encode("ascii")[:32].ljust(32, b" ")
    pvd[80:88] = both32(total)
    pvd[128:132] = both16(SECTOR)
    root = dir_record(b"\x00", 18, SECTOR, True)
    pvd[156 : 156 + len(root)] = root
    img[16 * SECTOR : 17 * SECTOR] = pvd
    img[17 * SECTOR] = 255
    img[17 * SECTOR + 1 : 17 * SECTOR + 6] = b"CD001"

    def put(lba: int, data: bytes) -> None:
        img[lba * SECTOR : lba * SECTOR + len(data)] = data

    put(18, directory(18, 18, [(b"PSP_GAME", 19, SECTOR, True)]))
    put(19, directory(19, 18, [(b"PARAM.SFO", 21, len(sfo), False), (b"SYSDIR", 20, SECTOR, True)]))
    put(20, directory(20, 19, [(b"BOOT.BIN", boot_lba, len(boot), False)]))
    put(21, sfo)
    put(boot_lba, boot)
    return bytes(img)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a synthetic ISO9660 disc image")
    parser.add_argument("out_file", help="Path to the output .iso")
    parser.add_argument("--disc-id", default="TEST00001", help="DISC_ID value")
    parser.add_argument("--disc-version", default="1.00", help="DISC_VERSION value")
    parser.add_argument("--title", default="Synthetic ISO Game", help="TITLE value")
    args = parser.parse_args()

    sfo = build_sfo({"DISC_ID": args.disc_id, "DISC_VERSION": args.disc_version, "TITLE": args.title})
    iso = build_iso(sfo, b"DUMMY_EXECUTABLE_CONTENT_FOR_ISO_SMOKE_TEST", "SYNTHETIC")
    out = Path(args.out_file)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(iso)
    return 0


if __name__ == "__main__":
    sys.exit(main())
