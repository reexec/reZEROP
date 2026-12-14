# 작업 로그: 프로젝트 부트스트랩 — reDMP2 템플릿, ULKS-46146 신원, lift·link·첫 부팅 측정 (issue #1)

* 설계: [docs/design/20261214-i001-project-bootstrap.md](../design/20261214-i001-project-bootstrap.md)
* 작업 지시: [docs/work-orders/20261214-i001-project-bootstrap.md](../work-orders/20261214-i001-project-bootstrap.md)
* issue: [reexec/reZEROP#1](https://github.com/reexec/reZEROP/issues/1)
* 브랜치: `i001-project-bootstrap`

---

## 1. 단계 A: 저장소 골격과 생성 코드 없는 빌드

### 수행 내용과 커밋
* `76d81e8` `Initial commit`(`main`, 빈 커밋). 그 뒤 `i001-project-bootstrap` 브랜치를 만들었다.
* `27c1500` 템플릿 생성:
  * `psp-recomp-project` 스킬(템플릿: reexec/reDMP2 v0.0.12 `fea8cfe`에서 autoplay·링크 디스크 교체·음악 오프셋을 빼고 ISO 직접 읽기를 더한 것)로 렌더링했다.
  * 값: `--game ZEROP --title "Pump It Up Zero Portable" --disc roms/<덤프>.iso --rights-holder ANDAMIRO`. 지역(한국판)은 시리얼에서 정해졌다.
  * submodule: `third_party/repsp` `a218257`(v0.0.38, ISO9660 이미지 마운트 [reexec/repsp#82](https://github.com/reexec/repsp/issues/82)), `third_party/psprecomp` `14749c1`(v0.6.0). repsp 하위 `SDL` `ee239da4`, `imgui` `c1aaac65`.
* ISO는 프로젝트 루트에서 `roms/`로 옮겼다(사용자 결정). 추출하지 않는다(사용자 결정, 2026-12-14). `.gitignore`가 `*.iso`와 `roms/`를 막는다.

### 검증
* Win64 Debug·Release(Visual Studio 17 2022 Build Tools, x64): 이 저장소 코드 경고 0. repsp가 가져오는 SDL3 헤더의 `warning C4819` 2건(한글 로케일 CP949)은 submodule이라 그대로 둔다.
* CTest **34/34 통과**(Debug, Release 각각, 생성 코드·게임 데이터 없음).
* 커밋 전 `git status`에서 ISO·`roms/`·실행 파일이 staging되지 않았음을 확인했다.

---

## 2. 단계 B: 디스크 식별, lift, link

### 디스크 등록과 식별
* `python scripts/recomp/register_disc.py roms`:
  * `roms/`의 ISO를 그대로 읽어 `variants.json`에 등록했다.
  * 값: `ULKS46146`, `1.04`, `BOOT.BIN`, 1,104,720 바이트, SHA-1 `46da609499ec053464803182d295000b9e6bb6b6`. 작업 지시의 기대값과 같다.
  * `roms`에 디스크가 하나라 첫 등록도 모음 폴더로 됐다.
* `rezerop.exe roms`(생성 코드 없는 Release 빌드): ISO를 식별했다(종료 코드 0).

### lift
* `python scripts/recomp/regenerate.py roms`:
  * lift 입력을 `build/lift-input/ULKS46146/BOOT.BIN`에 꺼냈다.
  * PRX(`0xFFA0`)라 `--base 0x08804000`, `--trampoline`.
  * 결과: 함수 5,019개, 내부 진입점 17,069개, import 186개, 생성 파일 82개.
* `regenerate.py roms --funcs-only`:
  * `.text` 커버리지 90.5%(557,256 / 615,752 바이트), 시드 2,317개.
  * 점프 테이블 40개 → 타깃 492개, 미해결 computed jump 0.
  * VFPU 196개(0.14%), invalid 93개(0.07%), 26개 라이브러리 205개 펌웨어 함수.
* `python tools/lift_audit.py --generated src/game/zerop/recomp/generated --base 0x08804000`:
  * 본문 5,019개, 데이터 오독 0, 꼬리 호출 SCC 102개.
  * 불일치 2건: `0x0889AC50`의 이미지 밖 `jal 0x01888204`(**미확정**), `0x088CF300`의 항상 참 분기(**추정** 무해).
* 세부는 [docs/analysis/executable.md](../analysis/executable.md)와 `docs/EXECUTABLE_DESIGN.*` §1·§2에 남겼다.

### 생성 코드를 포함한 빌드와 CTest
* CMake를 다시 구성해 Release와 Debug를 빌드했다. `rezerop_recomp`와 `rezerop.exe`가 링크됐고, 이 저장소 코드 경고는 0이다(생성 코드는 `/W0`).
* CTest **39/39 통과**(Release, Debug 각각). 게임 데이터가 있을 때만 등록되는 5개를 포함한다:
  * `app_smoke_registered_roms`(ISO 마운트, `--max-vblanks 10`)
  * `reloc_check_relocate`, `reloc_check`(repsp와 allegrexrecomp의 재배치 비교)
  * `lift_invariance`
  * `app_lift_check`
* `rezerop.exe roms --lift-check`:
  * entry `0x088606B8`, import stub 205개 검증.
  * 첫 펌웨어 호출은 `SysMemUserForUser` `0x7591C7DB`(`sceKernelSetCompiledSdkVersion`)이다.
  * 모듈 정보의 `$gp`는 `0x0`이다. 게임이 스스로 `$gp`를 설정하는지는 **미확정**이고, 단계 C의 부팅에서 확인한다.

### 커밋
* `variants.json`, `docs/analysis/executable.md`, `docs/analysis/README.md`, `docs/EXECUTABLE_DESIGN.*`, 이 작업 로그. 생성 코드와 `build/lift-input/`은 커밋하지 않는다(`.gitignore`).

---

## 3. 단계 C: 첫 부팅 측정과 문서

### C1. 첫 부팅
* `rezerop.exe roms --headless --max-vblanks 600`(Release, `REPSP_HLE_TRACE=1`, `--save-dir`·`--crash-dir`는 저장소 밖):
  * ISO가 `disc0:`/`umd0:`에 마운트되고 게스트가 `module_start`(`0x088606B8`)로 진입했다.
  * HLE 8회(SDK·컴파일러 버전, 스레드 생성·시작, 5.5 MiB 파티션 할당, 인터럽트 중지·재개) 뒤 미구현 `sceImpose` `0x24FD7BCF`에서 멈췄다(분류 (a), 종료 코드 0).
  * 표시 프레임 0, vblank 0.
* 창 모드 `rezerop.exe roms`(최대 1분): 같은 지점에서 멈췄다. 렌더러 OpenGL, 그리기 0, 첫 화면 없음.
* 크래시 보고서는 생기지 않았다(정상 종료 실행 폴더는 자동 정리됨). 로그는 커밋하지 않았다.
* 정지가 첫 파일 입출력 전이라, ISO 파일 읽기와 `sce_lbn` 사용은 아직 확인하지 못했다(**미확정**).

### C1a. 정적 import 커버리지
* `python tools/import_coverage.py roms`(ISO에서 `BOOT.BIN`을 읽음): 26개 라이브러리 205개 NID 중 **103개 구현(50.2%), 102개 미구현(49.8%)**(repsp v0.0.38 기준).
* 미구현이 큰 묶음:
  * 무선·애드혹(`sceNet*` 36, `sceWlanDrv` 1)
  * `ThreadManForUser` 14, `scePsmfPlayer` 12, `IoFileMgrForUser` 9(디렉터리 함수 등)
  * `sceUtility` 6, `sceAtrac3plus` 4, `sceUmdUser` 4, `UtilsForUser` 4

### C2. redump 대조
* 덤프의 섹터 수·크기·CRC-32·MD5·SHA-1이 [redump.org #4015](http://redump.org/disc/4015/)("Pump It Up: Zero Portable", ULKS 46146, 1.04)와 모두 일치한다(2026-12-14 조회).
* README, `docs/PROJECT_CHARTER.md`, `docs/guides/disc-image-check.md`에 redump 링크를 더했다. 템플릿 생성 때는 번호를 몰라 비워 두었던 자리다.

### C3. 문서
* `docs/analysis/disc-image.md`(신원, redump 대조, `PARAM.SFO`, 파일 구성)와 `docs/analysis/boot.md`(첫 부팅, import 커버리지, 후속 제안)를 새로 썼다.
* `docs/analysis/README.md` 색인과 `docs/EXECUTABLE_DESIGN.*` §3을 갱신했다.
* 설계 §6의 검증 7: `git grep -i -E "dmp2|djmax"` 결과는 출처 표기(AGENTS, CODING_STYLE, CREDITS, THIRD_PARTY_NOTICES, ARCHITECTURE, `src/recomp_abi/README.md`), reDMP2와의 비교(`docs/analysis/executable.md`, 설계), 패치 작성자 헤더(`patches/psprecomp/*.patch`)뿐이다.

### 남은 문제와 후속 issue 제안
1. repsp: `sceImpose` `0x24FD7BCF`(`sceImposeGetLanguageMode`로 **추정**). 첫 차단 지점이다. 이어서 부팅 경로에서 드러나는 커널 계열과 UMD 콜백을 측정하며 넓힌다.
2. repsp: `scePsmfPlayer` HLE 모듈(디스크의 `LIBPSMFPLAYER.PRX` 대체).
3. repsp: 무선·애드혹의 최소 HLE("사용 불가"를 돌려줌).
4. 이 저장소: `lift_audit.py` 불일치 `jal 0x01888204`, `.text` 커버리지 90.5%의 나머지, 모듈 정보 `$gp` = 0, 실제 ISO 파일 읽기와 `sce_lbn` 사용을 부팅이 진행된 뒤 다시 측정한다.
5. `sceLibFont`가 import에 없는데 디스크에 `LIBFONT.PRX`가 있는 이유(**미확정**).

---

# Work log: project bootstrap — reDMP2 template, ULKS-46146 identity, lift, link and first boot measurement (issue #1)

* Design, work order, issue and branch as above.

## 1. Phase A: repository skeleton and a build without generated code

* `76d81e8` empty `Initial commit` on `main`, then branch `i001-project-bootstrap`.
* `27c1500`: rendered with the `psp-recomp-project` skill (template: reexec/reDMP2 v0.0.12 `fea8cfe` without autoplay, link-disc swapping and music offset, plus in-place ISO reading).
  * Values: `--game ZEROP --title "Pump It Up Zero Portable" --rights-holder ANDAMIRO`; the region (Korea) comes from the serial.
  * Submodules: repsp `a218257` (v0.0.38, ISO9660 image mounts, [reexec/repsp#82](https://github.com/reexec/repsp/issues/82)) and psprecomp `14749c1` (v0.6.0).
* The ISO moved from the repository root to `roms/` (user decision); it is not extracted (user decision, 2026-12-14). `.gitignore` covers `*.iso` and `roms/`.
* Verified: Win64 Debug and Release with zero warnings in this repository's code (two `C4819` warnings from SDL3 headers under the CP949 locale stay, being submodule code). CTest **34/34** each, without generated code or game data. `git status` showed no ISO, `roms/` or executable staged.

## 2. Phase B: disc identity, lift, link

* **Registration and identification:**
  * `register_disc.py roms` read the ISO in place and registered `ULKS46146`, `1.04`, `BOOT.BIN`, 1,104,720 bytes, SHA-1 `46da609499ec053464803182d295000b9e6bb6b6`, as expected. With one disc in `roms`, the collection folder worked for the first registration.
  * `rezerop.exe roms` identified the ISO (exit code 0).
* **Lift:**
  * `regenerate.py roms` copied the lift input to `build/lift-input/ULKS46146/BOOT.BIN` and lifted the PRX with `--base 0x08804000 --trampoline`.
  * Result: 5,019 functions, 17,069 interior entries, 186 imports, 82 files.
  * `--funcs-only` (statistics): 90.5% `.text` coverage, 2,317 seeds, 40 jump tables → 492 targets, 0 unresolved computed jumps, 196 VFPU and 93 invalid instructions, 205 firmware functions across 26 libraries.
* **`lift_audit.py`:** 0 data-misread bodies, 102 tail-call SCCs, 2 mismatches (`jal 0x01888204` outside the image at `0x0889AC50`, **unresolved**; an always-taken branch at `0x088CF300`, **inferred** harmless). Details: [docs/analysis/executable.md](../analysis/executable.md).
* **Build with generated code:**
  * Release and Debug link with zero warnings in this repository's code.
  * CTest **39/39** each, including the five data-dependent tests: `app_smoke_registered_roms` (ISO mount), `reloc_check_relocate`, `reloc_check`, `lift_invariance`, `app_lift_check`.
  * `--lift-check`: entry `0x088606B8`, 205 import stubs verified, first firmware call `SysMemUserForUser` `0x7591C7DB` (`sceKernelSetCompiledSdkVersion`). The module info's `$gp` is `0x0`; whether the game sets `$gp` itself is **unresolved** and checked in phase C.
* **Committed:** `variants.json`, `docs/analysis/executable.md`, the analysis index, `docs/EXECUTABLE_DESIGN.*` and this log. Generated code and `build/lift-input/` are not committed (`.gitignore`).

## 3. Phase C: first boot measurement and documents

* **First boot**:
  * `rezerop.exe roms --headless --max-vblanks 600` (Release, `REPSP_HLE_TRACE=1`, saves and crashes outside the repository): the ISO mounted as `disc0:`/`umd0:` and the guest entered `module_start` (`0x088606B8`). After 8 HLE calls it stopped at the unimplemented `sceImpose` `0x24FD7BCF` (class (a), exit code 0), with 0 frames and 0 vblanks.
  * Windowed: the same stop, OpenGL renderer, 0 draws, no first frame.
  * No crash report was written. Logs are not committed.
  * The stop precedes any file I/O, so the title's ISO reads and any `sce_lbn` use are still **unresolved**.
* **Static import coverage** (`tools/import_coverage.py roms`, reading `BOOT.BIN` from the ISO): of 205 NIDs across 26 libraries, **103 implemented (50.2%) and 102 missing (49.8%)** against repsp v0.0.38. The largest missing groups:
  * wireless/ad-hoc (`sceNet*` 36, `sceWlanDrv` 1);
  * `ThreadManForUser` 14, `scePsmfPlayer` 12, `IoFileMgrForUser` 9;
  * `sceUtility` 6, `sceAtrac3plus` 4, `sceUmdUser` 4, `UtilsForUser` 4.
* **redump**: sectors, size, CRC-32, MD5 and SHA-1 all match [redump.org #4015](http://redump.org/disc/4015/) (read 2026-12-14). The redump link, left empty when the template was rendered, was added to README, `docs/PROJECT_CHARTER.md` and `docs/guides/disc-image-check.md`.
* **Documents**:
  * New: `docs/analysis/disc-image.md` and `docs/analysis/boot.md`.
  * Updated: the analysis index and `docs/EXECUTABLE_DESIGN.*` §3.
  * Design §6 item 7: `git grep -i -E "dmp2|djmax"` finds only attributions, comparisons with reDMP2, and the patch author headers.
* **Open problems and proposed follow-up issues**:
  1. repsp: `sceImpose` `0x24FD7BCF` (**inferred** `sceImposeGetLanguageMode`), the first blocker. Then the kernel-side functions and UMD callbacks the boot path reveals, widening by measurement.
  2. repsp: an `scePsmfPlayer` HLE module (replacing the disc's `LIBPSMFPLAYER.PRX`).
  3. repsp: a minimal wireless/ad-hoc HLE reporting "unavailable".
  4. This repository: re-measure, once boot progresses:
     * the `jal 0x01888204` mismatch;
     * the remaining 9.5% of `.text`;
     * the module info's `$gp` of 0;
     * real ISO reads and `sce_lbn` use.
  5. Why the disc carries `LIBFONT.PRX` although `sceLibFont` is not imported (**unresolved**).
