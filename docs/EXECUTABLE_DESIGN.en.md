# Original Executable Design Notes (Pump It Up Zero Portable, `ULKS-46146` v1.04)

This document accumulates confirmed structural facts about the original executable. Detailed evidence lives in the topic documents under `docs/analysis/`.

---

## 1. Executable Identity (**confirmed**, measured with `psp_disc.py inspect` when the project was created)

* Target executable: `PSP_GAME/SYSDIR/BOOT.BIN` (1,104,720 bytes, SHA-1 `46da609499ec053464803182d295000b9e6bb6b6`)
* Format: plain ELF, PRX (relocatable, e_type 0xFFA0)
* `e_entry`: `0x0005C6B8`
* Lift base (`lift.json` `base`): `0x08804000`

## 2. Code Footprint and Static Recompilation (**unresolved**)

* Filled in by bootstrap phase B from `regenerate.py` and `tools/lift_audit.py` (functions, interior entries, `.text` coverage, jump tables, VFPU and invalid words).

## 3. Firmware Interfaces and Assets (**unresolved**)

* Filled in by bootstrap phase C from `tools/import_coverage.py` (libraries and NIDs, implemented/missing in repsp) and the first boot measurement.
* The asset layout (`USRDIR`) is summarized from `docs/analysis/disc-image.md`.
