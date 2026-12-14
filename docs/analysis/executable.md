# 원본 실행 파일 분석: `BOOT.BIN` (`ULKS-46146` v1.04)

이 문서는 lift 입력 `PSP_GAME/SYSDIR/BOOT.BIN`의 구조와 정적 재컴파일 결과를 기록한다. 측정은 issue #1 단계 B에서 했다. ISO를 추출하지 않고 `roms/`의 ISO에서 읽었다. lift 입력 파일만 `build/lift-input/ULKS46146/BOOT.BIN`에 꺼냈다.

## 1. 실행 파일 신원과 형식 (**확인됨**)

| 항목 | 값 | 근거 |
|---|---|---|
| `BOOT.BIN` | 1,104,720 바이트, SHA-1 `46da609499ec053464803182d295000b9e6bb6b6` | `register_disc.py`, `variants.json` |
| 형식 | ELF32 MIPS LE, **PRX**(`e_type 0xFFA0`, 재배치 가능), 섹션 59개 | `allegrexrecomp info` |
| entry | `0x0005C6B8`(재배치 후 `0x088606B8`) | 같음 |
| `PT_LOAD` 0 | vaddr `0x00000000`, file = mem 887,304 바이트, `r-x` | 같음 |
| `PT_LOAD` 1 | vaddr `0x000D8A08`, file 1,628 바이트, mem 16,945,556 바이트(약 16.2 MiB, 대부분 BSS), `rw-` | 같음 |
| `.text` | `0x00000000` + 614,112 바이트 | 같음 |
| import stub | `0x00095EE0` + 1,640 바이트 | 같음 |
| 모듈 정보 | `0x00096770`, 이름 `PZero`, 속성 `0x0000`, exports `0x0009654C..0x0009655C`(함수 2개), imports `0x00096564..0x0009676C` | 같음 |
| `EBOOT.BIN` | `~PSP` 암호화, 1,105,056 바이트, SHA-1 `13f0f95c76269f45b49110e6615aa597ac6a6155`, 모듈 이름 `PZero` | `psp_disc.py inspect` |

* `BOOT.BIN`은 평문 PRX라 lift에 키가 필요 없다. `EBOOT.BIN` 복호화 결과와의 바이트 일치는 **미확정**이다(필요해지면 확인한다).
* reDMP1(DMP1)과 같은 재배치 PRX 형식이다. 기준 주소는 reDMP1·reDMP2와 같은 `0x08804000`(`lift.json` `base`)이다.

## 2. 정적 재컴파일 (**확인됨**)

`python scripts/recomp/regenerate.py roms`(`allegrexrecomp emit --base 0x08804000 --trampoline`, psprecomp `14749c1` + `patches/psprecomp/`):

* 코드 `0x08804000` + 887,304 바이트(명령 221,826개).
* 시드 2,317개: entry `0x088606B8`, export 2개, 재배치 포인터 2,314개.
* 함수 **5,019**개, 내부 진입점 **17,069**개. 생성 파일 82개(`zerop_funcs_000..078.c`, `zerop_funcs.h`, `zerop_imports.c`, `zerop_register.c`).
* 도달 바이트 557,256(**`.text`의 90.5%**, 615,752 바이트 기준).
* 점프 테이블 40개 → 타깃 492개. 해석하지 못한 computed jump 0건.
* 발견한 코드의 명령 139,314개 중 VFPU 196개(0.14%, trap으로 내보냄), invalid 93개(0.07%).
* 함수 모양: VFPU 사용 91개(1.8%), `jr $ra` 없음 3,082개(꼬리 호출이거나 데이터까지 따라간 것), computed jump 206개, scattered 217개(범위가 코드 크기보다 훨씬 큼, 경계 의심), 가장 큰 함수 `0x08818C30`(코드 9,796 바이트).

**추정**: 커버리지 90.5%는 reDMP2(97.5%)보다 낮다. 남은 약 58 KB가 데이터인지, 함수 포인터로만 닿는 코드인지는 **미확정**이다. scattered 217개와 함께 첫 부팅 이후의 디스패치 미스로 확인한다.

## 3. 펌웨어 import (**확인됨**, `allegrexrecomp funcs`)

* 고유 import 호출 186개. 필요한 펌웨어 함수는 26개 라이브러리 205개다.
* 라이브러리별 함수 수:
  * `ThreadManForUser` 38, `IoFileMgrForUser` 18, `sceNetAdhocctl` 16, `sceUtility` 16, `sceAtrac3plus` 14, `scePsmfPlayer` 12
  * `sceNetAdhocMatching` 10, `sceGe_user` 10, `sceUmdUser` 9, `sceAudio` 9, `ModuleMgrForUser` 7, `UtilsForUser` 7
  * `sceNetAdhoc` 6, `SysMemUserForUser` 6, `sceDisplay` 5, `sceNet` 4, `StdioForUser` 3
  * `sceCtrl` 2, `scePower` 2, `sceMpeg` 2, `Kernel_Library` 2, `LoadExecForUser` 2, `sceSuspendForUser` 2
  * `sceWlanDrv` 1, `sceImpose` 1, `sceHprm` 1
* reDMP2와 달리 `scePsmfPlayer`(12)와 `sceWlanDrv`가 있다. 디스크의 사용자 모드 PRX(`USRDIR/MODULE/LIBFONT.PRX`, `LIBPSMFPLAYER.PRX`, `PSMF.PRX`)와의 관계는 단계 C에서 기록한다.
* repsp 구현 여부의 대조(`tools/import_coverage.py`)는 단계 C에서 한다.

## 4. `lift_audit.py` (**확인됨**)

`python tools/lift_audit.py --generated src/game/zerop/recomp/generated --base 0x08804000`:

* 본문 5,019개(파일 79개), 알려진 thunk 22,088개.
* 본문 끝 분류: `jr_ra` 1,875, other 1,426, `j` 785, branch 742, branch-likely 74, `jal` 69, `jr_reg` 44, `syscall` 3, `jalr` 1.
* 데이터를 코드로 읽은 본문(해독 불가 워드로 끝나고 호출되지 않음): 0.
* 꼬리 호출만으로 이뤄진 순환(SCC): 102개.
* 불일치 2건:
  1. `0x0889AC50`의 `jal 0x01888204`: 이미지 밖(`0x01888204`)으로의 호출이다. 다음 주소 `0x0889AC54`는 다른 함수의 진입점이라 폴스루가 없다. 대상이 재배치되지 않은 주소이거나 데이터를 코드로 읽은 것으로 **추정**한다(**미확정**).
  2. `0x088C39AC` 본문 끝 `0x088CF300`의 `blez $zero, 0x088CF304`: 항상 참인 분기로, 다음 함수로 넘어간다. 의미상 문제는 없을 것으로 **추정**한다.

---

# Original executable analysis: `BOOT.BIN` (`ULKS-46146` v1.04)

This document records the structure of the lift input `PSP_GAME/SYSDIR/BOOT.BIN` and the static recompilation result, measured in issue #1 phase B. The ISO in `roms/` was read in place; only the lift input was copied to `build/lift-input/ULKS46146/BOOT.BIN`.

## 1. Identity and format (**confirmed**)

* `BOOT.BIN`: 1,104,720 bytes, SHA-1 `46da609499ec053464803182d295000b9e6bb6b6`; ELF32 MIPS LE **PRX** (`e_type 0xFFA0`, relocatable), 59 sections.
* Entry `0x0005C6B8` (`0x088606B8` after relocation).
* `PT_LOAD` 0: vaddr `0x0`, 887,304 bytes, `r-x`. `PT_LOAD` 1: vaddr `0x000D8A08`, file 1,628 bytes, memory 16,945,556 bytes (about 16.2 MiB, mostly BSS), `rw-`.
* `.text`: `0x0` + 614,112 bytes. Import stubs: `0x00095EE0` + 1,640 bytes.
* Module info at `0x00096770`: name `PZero`, attribute `0x0000`, 2 exported functions.
* `EBOOT.BIN` is `~PSP`-encrypted (1,105,056 bytes, SHA-1 `13f0f95c76269f45b49110e6615aa597ac6a6155`, module `PZero`).
* The plain PRX `BOOT.BIN` needs no keys. Byte identity with a decrypted `EBOOT.BIN` is **unresolved**.
* The format is the same relocatable PRX as reDMP1's, at the same base `0x08804000`.

## 2. Static recompilation (**confirmed**)

`regenerate.py roms` (`allegrexrecomp emit --base 0x08804000 --trampoline`; psprecomp `14749c1` + `patches/psprecomp/`):

* Code: 887,304 bytes (221,826 instructions).
* Seeds: 2,317 (the entry, 2 exports, 2,314 relocation pointers).
* **5,019** functions and **17,069** interior entries, in 82 generated files.
* **90.5%** of `.text` reached (557,256 of 615,752 bytes).
* 40 jump tables resolved to 492 targets; 0 unresolved computed jumps.
* Of 139,314 discovered instructions: 196 VFPU (0.14%, emitted as traps) and 93 invalid (0.07%).
* Function shape: 91 touch the VFPU, 3,082 have no `jr $ra`, 206 have computed jumps, 217 are scattered, and the largest is `0x08818C30` (9,796 bytes).
* **Inferred**: 90.5% coverage is below reDMP2's 97.5%. Whether the remaining ~58 KB is data or code reached only through pointers is **unresolved**; it will be checked through dispatch misses after the first boot.

## 3. Firmware imports (**confirmed**)

* 186 distinct import calls, needing 205 firmware functions across 26 libraries (per-library counts in the Korean section).
* Unlike reDMP2, the imports include `scePsmfPlayer` (12) and `sceWlanDrv`. Their relation to the disc's user-mode PRX modules (`LIBFONT.PRX`, `LIBPSMFPLAYER.PRX`, `PSMF.PRX`) is recorded in phase C, together with the repsp coverage check (`tools/import_coverage.py`).

## 4. `lift_audit.py` (**confirmed**)

* 5,019 bodies in 79 files; 22,088 known thunks.
* Body-end classification: `jr_ra` 1,875, other 1,426, `j` 785, branch 742, branch-likely 74, `jal` 69, `jr_reg` 44, `syscall` 3, `jalr` 1.
* 0 bodies of data misread as code; 102 tail-call-only cycles (SCCs).
* Two mismatches:
  1. `jal 0x01888204` at `0x0889AC50` calls outside the image, with no fall-through. It is **inferred** to be an unrelocated target or data read as code (**unresolved**).
  2. `blez $zero, 0x088CF304` at `0x088CF300` (end of body `0x088C39AC`) is an always-taken branch into the next function, **inferred** harmless.
