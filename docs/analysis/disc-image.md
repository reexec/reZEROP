# 원본 UMD 분석: `ULKS-46146` (Pump It Up Zero Portable, 한국판, v1.04)

이 문서는 원본 디스크 덤프의 신원과 파일 구성을 기록한다. 측정은 issue #1 단계 C에서 했다. ISO를 추출하지 않고 읽었다(`psp_disc.py inspect --hash`, `scripts/recomp/disc_resolver.py`의 `IsoImage`).

## 1. 신원과 redump 대조 (**확인됨**)

| 항목 | 덤프 측정값 | redump [#4015](http://redump.org/disc/4015/) |
|---|---|---|
| 타이틀 | `PARAM.SFO` `TITLE` `PUMPITUPZERO` | Pump It Up: Zero Portable (펌프 잇 업: 제로 포터블) |
| 시리얼 | `DISC_ID` `ULKS46146` | ULKS 46146 (내부 시리얼 `ULKS-46146`) |
| 버전 | `DISC_VERSION` 1.04 | 1.04, Original |
| 섹터 / 크기 | 879,712 / 1,801,650,176 바이트 | 879712 / 1801650176 |
| CRC-32 | `19ea8a42` | `19ea8a42` |
| MD5 | `9a719c7cdde950071d125401a29a4d4c` | 같음 |
| SHA-1 | `fc5162a11c7355ca194e35a71d87ead00ccf8f42` | 같음 |
| 볼륨 레이블 | `UP` | `UP` |
| PVD 생성 시각 | `2007081011245200`, 시간대 바이트 `$`(+09:00) | 2007-08-10 11:24:52.00 +09:00 |

* 덤프는 redump #4015와 **1바이트도 다르지 않다**(크기와 해시 세 가지가 모두 같다). redump 페이지는 2026-12-14에 조회했다(최종 수정 2025-10-14). 페이지에는 레이어 브레이크 442560, 마스터링 코드 `ULKS-46146 A0 1` / `A1 1`(IFPI L271), 바코드 `8 809169 610110`도 적혀 있다.
* 표기: 이 프로젝트 문서의 타이틀은 사용자 결정에 따라 "Pump It Up Zero Portable"로 쓴다. redump의 표기는 콜론이 들어간 "Pump It Up: Zero Portable"이다.

## 2. `PARAM.SFO` (**확인됨**)

`BOOTABLE` 1, `CATEGORY` `UG`, `DISC_ID` `ULKS46146`, `DISC_NUMBER` 1, `DISC_TOTAL` 1, `DISC_VERSION` 1.04, `PARENTAL_LEVEL` 3, `PSP_SYSTEM_VER` 3.51, `REGION` 32768, `TITLE` `PUMPITUPZERO`.

## 3. 파일 구성 (**확인됨**)

파일은 모두 1,001개, 1,766,175,216 바이트다.

| 경로 | 파일 수 | 바이트 | 비고 |
|---|---:|---:|---|
| `UMD_DATA.BIN` | 1 | 48 | |
| `PSP_GAME/` | 3 | 91,361 | `PARAM.SFO`, `ICON0.PNG`, `PIC1.PNG` |
| `PSP_GAME/SYSDIR/` | 2 | 2,209,776 | `BOOT.BIN`(평문 PRX), `EBOOT.BIN`(`~PSP`). 세부: [executable.md](executable.md) |
| `PSP_GAME/SYSDIR/UPDATE/` | 3 | 21,540,128 | 펌웨어 업데이터(`DATA.BIN`, `EBOOT.BIN`, `PARAM.SFO`) |
| `PSP_GAME/USRDIR/`(최상위) | 7 | 5,736,795 | `00.DAT`, `COMBO.DAT`, `STEP.DAT`, `CREDIT.PMF`, `KOREAN_6/8/10.PGF` |
| `PSP_GAME/USRDIR/MODULE/` | 3 | 65,200 | `LIBFONT.PRX`(22,976), `LIBPSMFPLAYER.PRX`(35,168), `PSMF.PRX`(7,056) |
| `PSP_GAME/USRDIR/AUDIO/` | 241 | 223,684,240 | |
| `PSP_GAME/USRDIR/BGA/` | 424 | 1,450,170,721 | |
| `PSP_GAME/USRDIR/TITLE/` | 147 | 49,818,702 | |
| `PSP_GAME/USRDIR/WALLPAPER/` | 146 | 11,058,645 | |
| `PSP_GAME/USRDIR/WAVE/` | 24 | 1,799,600 | |

* 확장자별 파일 수: `.PMF` 337, `.AT3` 241, `.PNG` 148, `.JPG` 146, `.DAT` 91, `.VAG` 24, `.BIN` 5, `.PGF` 3, `.PRX` 3, `.SFO` 2, `.ZIP` 1.
* **추정**:
  * `AUDIO/`의 `.AT3`는 곡 음원(ATRAC3plus)이다.
  * `BGA/`의 `.PMF`는 곡 배경 영상(MPEG-4 AVC)이다.
  * `.PGF`는 한국어 글꼴로, `LIBFONT.PRX`가 읽는다.
  * 이름에서 나온 추정이며, 형식은 후속 작업에서 확인한다.
* 디스크의 사용자 모드 PRX(`MODULE/*.PRX`)는 AGENTS.md 규칙대로 펌웨어 라이브러리로 보고 NID 경계에서 HLE한다. `BOOT.BIN`은 `scePsmfPlayer` 함수 12개를 import한다(`LIBPSMFPLAYER.PRX`가 제공하는 것으로 **추정**). `sceLibFont`는 `BOOT.BIN`의 import에 없다. `LIBFONT.PRX`를 어떻게 쓰는지는 **미확정**이다.

---

# Original UMD analysis: `ULKS-46146` (Pump It Up Zero Portable, Korea, v1.04)

This document records the identity and file layout of the original disc dump, measured in issue #1 phase C by reading the ISO in place (`psp_disc.py inspect --hash` and `IsoImage` in `scripts/recomp/disc_resolver.py`).

## 1. Identity and redump comparison (**confirmed**)

* The dump matches redump [#4015](http://redump.org/disc/4015/) ("Pump It Up: Zero Portable", ULKS 46146, version 1.04, Original) exactly:
  * 879,712 sectors and 1,801,650,176 bytes.
  * CRC-32 `19ea8a42`, MD5 `9a719c7cdde950071d125401a29a4d4c`, SHA-1 `fc5162a11c7355ca194e35a71d87ead00ccf8f42`.
  * Volume label `UP`; PVD creation time 2007-08-10 11:24:52.00 +09:00.
* The redump page was read on 2026-12-14 (last modified 2025-10-14). It also lists layer break 442560, mastering codes `ULKS-46146 A0 1` / `A1 1` (IFPI L271) and barcode `8 809169 610110`.
* Naming: this project's documents write the title "Pump It Up Zero Portable" (user decision); redump writes "Pump It Up: Zero Portable".

## 2. `PARAM.SFO` (**confirmed**)

`BOOTABLE` 1, `CATEGORY` `UG`, `DISC_ID` `ULKS46146`, `DISC_NUMBER` 1, `DISC_TOTAL` 1, `DISC_VERSION` 1.04, `PARENTAL_LEVEL` 3, `PSP_SYSTEM_VER` 3.51, `REGION` 32768, `TITLE` `PUMPITUPZERO`.

## 3. File layout (**confirmed**)

1,001 files, 1,766,175,216 bytes; per-folder counts in the table above.

* `USRDIR/MODULE/` holds `LIBFONT.PRX`, `LIBPSMFPLAYER.PRX` and `PSMF.PRX`.
* Files by extension: `.PMF` 337, `.AT3` 241, `.PNG` 148, `.JPG` 146, `.DAT` 91, `.VAG` 24, `.BIN` 5, `.PGF` 3, `.PRX` 3, `.SFO` 2, `.ZIP` 1.
* **Inferred** from file names (formats are checked later):
  * the `.AT3` files in `AUDIO/` are song audio (ATRAC3plus);
  * the `.PMF` files in `BGA/` are song background videos (MPEG-4 AVC);
  * the `.PGF` files are Korean fonts read by `LIBFONT.PRX`.
* The disc's user-mode PRX modules are firmware libraries, HLE'd at the NID boundary (AGENTS.md). `BOOT.BIN` imports 12 `scePsmfPlayer` functions (**inferred** to come from `LIBPSMFPLAYER.PRX`). `sceLibFont` is not among its imports; how `LIBFONT.PRX` is used is **unresolved**.
