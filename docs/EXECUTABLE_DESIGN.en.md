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

## 3. Firmware Interfaces and Assets (**confirmed** / **inferred**)

* **Confirmed**: 205 distinct NIDs imported across 26 libraries; against repsp v0.0.41 (`dec18cb`), 133 (64.9%) are implemented and 72 (35.1%) missing. The boot passes disc module loading, the save-data check, the first video (`BGA/ENSIDE.PMF`, played from the ISO), save creation and the intro videos, and reaches the title-screen stage (background video plus ATRAC3plus BGM) without stopping. With the windowed OpenGL renderer the guest stops right after the video on an access past the end of VRAM, and the host hangs (see [docs/analysis/boot.md](analysis/boot.md)).
* **Confirmed**: the disc carries three user-mode PRX modules (`LIBFONT.PRX`, `LIBPSMFPLAYER.PRX`, `PSMF.PRX`); imports include 12 `scePsmfPlayer`, 36 ad-hoc (`sceNet*`) and `sceWlanDrv`.
* **Confirmed**: assets are `USRDIR/AUDIO` (241 `.AT3`), `BGA` (`.PMF`, about 1.45 GB), `TITLE`, `WALLPAPER`, `WAVE` (`.VAG`) and Korean `.PGF` fonts (see [docs/analysis/disc-image.md](analysis/disc-image.md)).
* **Unresolved**: the full runtime thread layout, `sce_lbn` use, and asset formats (analyzed once boot progresses). ISO file reads are **confirmed** by video playback and module loading.
