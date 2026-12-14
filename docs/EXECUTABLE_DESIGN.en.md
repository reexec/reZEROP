# Original Executable Design Notes (Pump It Up Zero Portable, `ULKS-46146` v1.04)

This document accumulates confirmed structural facts about the original executable. Detailed evidence lives in the topic documents under `docs/analysis/`.

---

## 1. Executable Identity (**confirmed**, measured with `psp_disc.py inspect` when the project was created)

* Target executable: `PSP_GAME/SYSDIR/BOOT.BIN` (1,104,720 bytes, SHA-1 `46da609499ec053464803182d295000b9e6bb6b6`)
* Format: plain ELF, PRX (relocatable, e_type 0xFFA0)
* `e_entry`: `0x0005C6B8` (`0x088606B8` after relocation)
* Lift base (`lift.json` `base`): `0x08804000`
* Module name `PZero`; two `PT_LOAD` segments: 887,304 bytes of code (`r-x`), and data with 1,628 bytes in the file and 16,945,556 in memory (about 16.2 MiB, mostly BSS). Details: [docs/analysis/executable.md](analysis/executable.md)

## 2. Code Footprint and Static Recompilation (**confirmed**, issue #1 phase B)

* `allegrexrecomp emit --base 0x08804000 --trampoline` (on `BOOT.BIN` copied out of the ISO):
  * `5,019` functions, `17,069` interior entries, `90.5%` `.text` coverage (`557,256 / 615,752` bytes).
  * `40` jump tables resolved to `492` targets, `0` unresolved computed jumps.
  * `196` VFPU instructions (`0.14%`), `93` invalid words (`0.07%`).
* `lift_audit.py`: `0` data-misread bodies, `2` mismatches (one is `jal 0x01888204` outside the image, **unresolved**), `102` tail-call SCCs.
* Win64 Debug/Release with the generated code build, and CTest passes 39/39.

## 3. Firmware Interfaces and Assets (**unresolved**)

* Filled in by bootstrap phase C from `tools/import_coverage.py` (libraries and NIDs, implemented/missing in repsp) and the first boot measurement.
* The asset layout (`USRDIR`) is summarized from `docs/analysis/disc-image.md`.
