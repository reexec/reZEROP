# 작업 지시: 프로젝트 부트스트랩 (issue #1)

설계: [20261214-i001-project-bootstrap.md](../design/20261214-i001-project-bootstrap.md). 브랜치: `i001-project-bootstrap`. 커밋 제목 끝에 `(#1)`.

## 단계 A: 저장소 골격과 생성 코드 없는 빌드

1. (스킬이 수행함) 템플릿 생성, `git init`, submodule `third_party/repsp`(`a218257`)와 `third_party/psprecomp`(`14749c1`) 추가 및 재귀 초기화.
2. 검증: `scripts/build_win64.ps1 -Config Debug`와 `-Config Release`로 생성 코드 없이 빌드하고 CTest 전체 통과. 이 저장소 코드의 경고 0.
3. `git status`에 게임 데이터(ISO, `roms/`)가 없는지 확인하고 커밋한다.

## 단계 B: 디스크 식별, lift, link

1. 덤프 배치: ISO를 추출하지 않고 그대로 `roms/`에 둔다(이미 프로젝트 루트에 있으면 `roms/`로 옮긴다).
2. `python scripts/recomp/register_disc.py roms`로 `variants.json`을 만든다(`roms`에 디스크가 하나면 첫 등록도 된다). 기대값: `ULKS46146`, `1.04`, `BOOT.BIN`, SHA-1 `46da609499ec053464803182d295000b9e6bb6b6`.
3. 앱이 `roms`를 식별하는지 확인한다(생성 코드 없는 빌드에서 종료 코드 0).
4. `python scripts/recomp/regenerate.py roms`로 `generated/`를 만든다. 함수 수, 내부 진입점 수, `.text` 커버리지, 경고를 기록하고 `python tools/lift_audit.py`도 실행한다.
5. CMake를 다시 구성해 생성 코드를 포함한 Release(필요하면 Debug도) 빌드, 링크, CTest. 실패하는 테스트는 끄지 않고 원인과 함께 기록한다.
6. 커밋(`variants.json`, 문서. 생성 코드는 커밋하지 않음).

## 단계 C: 첫 부팅 측정과 문서

1. `rezerop roms --headless --max-vblanks 600`와 창 모드 `rezerop roms`(최대 1분)를 실행한다. 정지 분류, 마지막 로그 80줄, 미구현 import, 첫 화면 여부를 기록한다. 로그 파일은 커밋하지 않는다.
2. `python tools/import_coverage.py roms`로 import NID와 repsp HLE 등록을 대조한다.
3. 문서: `docs/analysis/disc-image.md`(redump 대조 포함), `docs/analysis/executable.md`, `docs/analysis/boot.md`(확인됨/추정/미확정 구분), `docs/analysis/README.md` 색인, `docs/EXECUTABLE_DESIGN.ko.md`/`.en.md`.
4. 작업 로그 `docs/work-logs/20261214-i001-project-bootstrap.md`: 단계별 수행 내용, 명령, 결과 수치, 남은 문제와 후속 issue 제안.
5. 설계 §6의 검증 7을 확인하고 커밋한다.

## 금지

* push, PR, 태그, issue 생성은 사용자 승인 없이 하지 않는다.
* repsp·psprecomp submodule 안의 파일을 고치지 않는다. 필요하면 멈추고 보고한다(repsp 변경은 repsp issue로).
* PPSSPP·FFmpeg 코드를 가져오지 않는다.

---

# Work order: project bootstrap (issue #1)

Design: [20261214-i001-project-bootstrap.md](../design/20261214-i001-project-bootstrap.md). Branch: `i001-project-bootstrap`. Commit titles end with `(#1)`.

## Phase A: repository skeleton and a build without generated code

1. (Done by the skill) Render the template, `git init`, add and recursively initialize the submodules `third_party/repsp` (`a218257`) and `third_party/psprecomp` (`14749c1`).
2. Verify: Debug and Release build without generated code (`scripts/build_win64.ps1`), all CTest tests pass, zero warnings in this repository's code.
3. Check `git status` for game data (ISO, `roms/`) and commit.

## Phase B: disc identity, lift, link

1. Place the dump: put the ISO in `roms/` as it is, without extracting it (move it there if it sits at the repository root).
2. `register_disc.py roms` writes `variants.json` (with a single disc in `roms` the first registration works too) (expected `ULKS46146`, `1.04`, `BOOT.BIN`, SHA-1 `46da609499ec053464803182d295000b9e6bb6b6`).
3. The app identifies `roms` (exit code 0 in the build without generated code).
4. `regenerate.py roms` produces `generated/`; record function count, internal entries, `.text` coverage and warnings, and run `tools/lift_audit.py`.
5. Re-run CMake configure; build with the generated code, link, CTest. Failing tests are not disabled; record them with their cause.
6. Commit (`variants.json`, documents; never generated code).

## Phase C: first boot measurement and documents

1. Run `rezerop roms --headless --max-vblanks 600` and windowed `rezerop roms` (at most a minute); record the stop class, the last 80 log lines, unimplemented imports and whether a first frame appears. Logs are not committed.
2. Match import NIDs against repsp's HLE registrations with `tools/import_coverage.py`.
3. Documents: `docs/analysis/disc-image.md` (with the redump comparison), `executable.md`, `boot.md`, the analysis index, `docs/EXECUTABLE_DESIGN.ko.md`/`.en.md`.
4. Work log `docs/work-logs/20261214-i001-project-bootstrap.md`: what was done per phase, commands, numbers, open problems and proposed follow-up issues.
5. Check design §6 item 7 and commit.

## Not allowed

* No push, pull request, tag or issue without the user's approval.
* No edits inside the repsp or psprecomp submodules; stop and report (repsp changes go through repsp issues).
* No PPSSPP or FFmpeg code.
