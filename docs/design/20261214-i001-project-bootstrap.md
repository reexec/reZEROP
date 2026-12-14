# 설계: 프로젝트 부트스트랩 — reDMP2 템플릿 생성, ULKS-46146 신원, lift·link·첫 부팅 측정 (issue #1)

## 1. 요구사항

* PSP 게임 Pump It Up Zero Portable(한국판 `ULKS-46146`, 디스크 버전 1.04)를 정적 재컴파일 + 디컴파일 + HLE로 포팅하는 프로젝트를 만든다. 원격 저장소는 `reexec/reZEROP`.
* 저장소 구조, 작업 규칙, 코드는 `psp-recomp-project` 스킬의 템플릿으로 만든다. 템플릿은 [reexec/reDMP2](https://github.com/reexec/reDMP2)(v0.0.12, `fea8cfe`)에서 타이틀 고유 기능(autoplay, 링크 디스크 교체, 음악 오프셋)을 뺀 것이다.
* 공유 런타임은 [reexec/repsp](https://github.com/reexec/repsp), lifter는 [sp00nznet/psprecomp](https://github.com/sp00nznet/psprecomp)다(둘 다 submodule).
* psprecomp ABI 어댑터(`src/recomp_abi/`)는 reDMP2에서 **복사**한 것이다. 별도 저장소로의 분리는 **미확정**(reDMP1/reDMP2 i001에서 이어받음).
* 범위는 구조·규칙·문서·디스크 식별·lift에 더해 생성 코드의 link와 첫 실행에서 어디서 멈추는지의 **측정·기록**까지다. 멈춘 원인을 고치는 것은 후속 issue다.

## 2. 디스크와 실행 파일 (프로젝트 생성 시 측정)

| 항목 | 값 | 근거 |
|---|---|---|
| ISO | 879,712 섹터, 1,801,650,176 바이트, CRC-32 `19ea8a42`, MD5 `9a719c7cdde950071d125401a29a4d4c`, SHA-1 `fc5162a11c7355ca194e35a71d87ead00ccf8f42` | `psp_disc.py inspect --hash` (redump 대조는 단계 C) |
| 볼륨 레이블 | `UP` | PVD |
| `PARAM.SFO` | `DISC_ID` `ULKS46146`, `DISC_VERSION` 1.04, `TITLE` `PUMPITUPZERO` | 직접 파싱 |
| `BOOT.BIN` (lift 입력) | plain ELF, PRX (relocatable, e_type 0xFFA0), 1,104,720 바이트, SHA-1 `46da609499ec053464803182d295000b9e6bb6b6`, entry `0x0005C6B8` | 직접 파싱 |
| lift 기준 주소 | `0x08804000` (`lift.json` `base`) | PRX는 reDMP1/reDMP2와 같은 재배치 주소, `ET_EXEC`는 첫 `PT_LOAD` 주소 |

* 디스크 위의 사용자 모드 PRX(`USRDIR` 아래 `*.prx`)가 있으면 AGENTS.md 규칙대로 펌웨어 라이브러리로 보고 NID 경계에서 HLE한다. 목록은 `docs/analysis/disc-image.md`에 남긴다.
* 실행 파일이 `~PSP` 암호화만 있고 평문 `BOOT.BIN`이 없으면 lift 전에 복호화가 필요하다(키 자료는 커밋하지 않는다). 이 경우 단계 B 전에 사용자 결정을 받는다.

## 3. 레이어 구조

reDMP2와 같다. 이름만 `dmp2`/`redmp2` → `zerop`/`rezerop`로 바뀐다.

```mermaid
flowchart TD
    APP["app: rezerop<br/>settings, settings UI, orchestration"] --> GAME["game/zerop (rezerop_game)<br/>profile, variants, decomp/"]
    APP --> HLE["repsp HLE<br/>kernel, display, ge, ctrl, audio, sascore,<br/>atrac, mpeg, utility, ..."]
    GAME --> GEN["rezerop_recomp<br/>lifted C (generated/, local only)"]
    GEN --> ABI["recomp_abi (rezerop_recomp_abi)<br/>copied from reDMP2"]
    ABI --> REC["repsp recomp contract"]
    REC --> RT["repsp runtime"]
    HLE --> RT
    RT --> PLAT["repsp platform<br/>Win32/Linux, SDL3 + OpenGL"]
    PSPR["third_party/psprecomp<br/>allegrexrecomp + patches/psprecomp"] -. "generates" .-> GEN
```

## 4. 템플릿에서 가져온 것

| 항목 | 처리 |
|---|---|
| `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/CODING_STYLE.md`, `LICENSE`, `.gitattributes`, `.gitignore` | reDMP2 규칙 그대로, 이름·타이틀·ID만 치환 |
| `README.md`, `ARCHITECTURE.md`, `CREDITS.md`, `THIRD_PARTY_NOTICES.md`, `docs/PROJECT_CHARTER.md`, `docs/EXECUTABLE_DESIGN.*` | 이 프로젝트의 현재 상태로 작성됨 |
| `CMakeLists.txt`, `CMakePresets.json`, `cmake/`, `src/recomp_abi/`, `src/game/zerop/`, `include/rezerop/`, `src/app/`, `tests/`, `scripts/`, `tools/`, `patches/psprecomp/`, `.github/workflows/` | reDMP2 코드에서 이름 치환, autoplay·링크 디스크·음악 오프셋 제거 |
| `docs/guides/` | 일반 절차만(빌드, 디스크 확인, 코덱 플러그인, 크래시 보고, 실행·추적) |
| `docs/analysis/`, `docs/kb/`, `docs/work-logs/`, `docs/release-notes/` | 새로 시작 |

* submodule 고정점: `third_party/repsp` `a218257`(v0.0.38), `third_party/psprecomp` `14749c1`(v0.6.0). psprecomp는 reDMP2와 같은 고정점이라 복사한 어댑터와 패치가 그대로 맞는다. repsp는 ISO9660 이미지 마운트(repsp #82, v0.0.38)가 필요하다. 덤프는 추출하지 않고 ISO 그대로 읽는다.
* `VERSION`은 `0.0.0`에서 시작한다(첫 머지에서 0.0.1).

## 5. 첫 부팅 측정

* `rezerop roms`를 창 모드와 `--headless --max-vblanks N`으로 실행해, 정지 분류(종료 코드 0/10/11/12)와 마지막 로그, 첫 화면 여부를 기록한다.
* `tools/import_coverage.py`로 import NID를 repsp가 등록한 HLE와 대조해 미구현 목록을 `docs/analysis/boot.md`에 남긴다.
* 고치지 않는다. 결과를 바탕으로 후속 issue(대부분 repsp issue)를 제안한다.

## 6. 검증

1. Win64 Debug/Release가 경고 없이 빌드되고, 생성 코드 없이(CI 조건) CTest가 통과한다.
2. 앱 smoke: 인자 없음, 없는 폴더, `PARAM.SFO` 없는 폴더, 손상된 SFO, 등록되지 않은 `DISC_ID`를 0이 아닌 종료 코드로 거부한다.
3. 로컬: `register_disc.py roms`(ISO를 그대로 읽음)가 §2의 값으로 `variants.json`을 만들고 앱이 그 폴더를 식별한다.
4. 로컬: `regenerate.py`가 `generated/`를 만들고, 함수 수·진입점 수·`.text` 커버리지와 `lift_audit.py` 결과를 `docs/analysis/executable.md`에 남긴다.
5. 로컬: 생성 코드를 포함한 빌드가 링크되고, CTest가 통과한다(실패하면 원인과 함께 기록한다).
6. 로컬: §5의 측정 결과가 `docs/analysis/boot.md`와 작업 로그에 있다.
7. `git status`에 게임 데이터와 생성 코드가 없다. `git grep -i -E "dmp2|djmax"`의 결과는 출처 표기뿐이다.

---

# Design: project bootstrap — reDMP2 template, ULKS-46146 identity, lift, link and first boot measurement (issue #1)

## 1. Requirements

* Create the project porting the PSP game Pump It Up Zero Portable (Korea build `ULKS-46146`, disc version 1.04) by static recompilation + decompilation + HLE. The remote is `reexec/reZEROP`.
* Structure, rules and code come from the `psp-recomp-project` skill's template: [reexec/reDMP2](https://github.com/reexec/reDMP2) (v0.0.12, `fea8cfe`) without its title-specific features (autoplay, link-disc swapping, music offset).
* The shared runtime is [reexec/repsp](https://github.com/reexec/repsp); the lifter is [sp00nznet/psprecomp](https://github.com/sp00nznet/psprecomp) (both submodules).
* The psprecomp ABI adapter (`src/recomp_abi/`) is **copied** from reDMP2; splitting it into its own repository stays **unresolved**.
* Scope: structure, rules, documents, disc identity and lift, plus linking the generated code and **measuring and recording** where the first run stops. Fixing it is follow-up work.

## 2. Disc and executable (measured at project creation)

See the table above: ISO hashes, volume label, `PARAM.SFO`, the lift input `BOOT.BIN` (plain ELF, PRX (relocatable, e_type 0xFFA0), SHA-1 `46da609499ec053464803182d295000b9e6bb6b6`), and the lift base `0x08804000`.

* User-mode PRX modules on the disc (`*.prx` under `USRDIR`) are treated as firmware libraries and HLE'd at the NID boundary (AGENTS.md); they are listed in `docs/analysis/disc-image.md`.
* If the disc only has a `~PSP`-encrypted executable and no plain `BOOT.BIN`, it must be decrypted before lifting (key material is never committed); the user decides before phase B.

## 3. Layer structure

The same as reDMP2 with `dmp2`/`redmp2` renamed to `zerop`/`rezerop` (diagram above).

## 4. What came from the template

See the table above. Submodule pins: `third_party/repsp` `a218257` (v0.0.38; ISO9660 image mounts, repsp #82, are required since dumps are read in place), `third_party/psprecomp` `14749c1` (v0.6.0). `VERSION` starts at `0.0.0`.

## 5. First boot measurement

Run `rezerop roms` windowed and with `--headless --max-vblanks N`; record the stop class (exit code 0/10/11/12), the last log lines and whether a first frame appears; match the imports against repsp with `tools/import_coverage.py` into `docs/analysis/boot.md`. Nothing is fixed; follow-up issues (mostly repsp issues) are proposed.

## 6. Verification

1. Win64 Debug/Release build without warnings; CTest passes without generated code (the CI condition).
2. App smoke tests reject no arguments, a missing folder, a folder without `PARAM.SFO`, a corrupt SFO and an unregistered `DISC_ID`.
3. Local: `register_disc.py roms` (reading the ISO in place) writes `variants.json` with the §2 values and the app identifies the folder.
4. Local: `regenerate.py` produces `generated/`; counts, coverage and the `lift_audit.py` result go to `docs/analysis/executable.md`.
5. Local: the build with generated code links and CTest passes (failures are recorded with their cause).
6. Local: the §5 measurement is in `docs/analysis/boot.md` and the work log.
7. `git status` shows no game data or generated code; `git grep -i -E "dmp2|djmax"` finds only attributions.
