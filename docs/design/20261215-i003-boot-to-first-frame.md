# 설계: 부팅 경로 진행 — repsp 고정 갱신과 재측정 (issue #3)

## 1. 요구사항

* issue #1의 첫 부팅은 HLE 8회 뒤 미구현 `sceImpose` `0x24FD7BCF`에서 멈췄다. 파일을 읽기 전이고 첫 프레임 전이다([`docs/analysis/boot.md`](../analysis/boot.md)).
* 부팅 경로 HLE는 이 저장소가 아니라 repsp의 일이다(AGENTS.md: `third_party` 안은 고치지 않고 repsp issue로). repsp에서 다음 두 작업이 머지됐다.
  * [reexec/repsp#84](https://github.com/reexec/repsp/issues/84)(v0.0.39): `sceImposeGetLanguageMode`, UMD 콜백, NID 이름 41개.
  * [reexec/repsp#86](https://github.com/reexec/repsp/issues/86)(v0.0.40): `scePsmfPlayer`, 디스크 PSMF·폰트 모듈 로드, 커널 mutex, libc 시간, 스레드 함수, `sceHprm`.
* 이 issue는 `third_party/repsp`를 v0.0.40(`1f4b1b7`)으로 옮기고 부팅을 다시 측정해 분석 문서를 갱신한다.

## 2. 변경

1. **submodule**: `third_party/repsp` `a218257`(v0.0.38) → `1f4b1b7`(v0.0.40). psprecomp 고정은 그대로라 `src/recomp_abi/`는 바뀌지 않는다.
2. **앱**: 바꾸지 않는다. v0.0.40의 새 함수는 앱이 이미 부르는 `repsp::hle::kernel::Register`, `ctrl::Register`, `mpeg::Register`가 등록한다. 새 HLE 모듈은 없다.
3. **문서**:
   * `docs/analysis/boot.md`를 v0.0.40 기준으로 다시 쓴다(정지 지점과 분류, 도달한 단계, 표시 프레임, ISO 파일 읽기, 정적 대조). issue #1의 측정은 진행 이력으로 줄여 남긴다.
   * `THIRD_PARTY_NOTICES.md`의 고정점, `EXECUTABLE_DESIGN`의 정적 대조 수치.
   * issue #1의 설계·작업 로그·릴리스 노트는 당시 기록이므로 고치지 않는다.

## 3. 측정 방법

* Release 빌드, `roms/`의 ISO 그대로. 헤드리스 600 vblank와 1800 vblank, 창 모드 최대 1분. `--save-dir`/`--crash-dir`는 저장소 밖 임시 디렉터리.
* `python tools/import_coverage.py roms`.
* 반복되는 동작(재시도, 저장 반복)은 횟수와 간격을 적는다.

## 4. 검증

1. Win64 Debug/Release 빌드(이 저장소 코드 경고 0), 생성 코드 포함 CTest 전체 통과.
2. 측정 결과를 `boot.md`와 작업 로그에 숫자 그대로 적는다.
3. `git status`에 게임 데이터·생성 코드가 없는지 확인한다.

## 5. 추가: v0.0.41로 다시 고정

v0.0.40 측정에서 드러난 두 정지 지점(자동 저장 반복, BGM 시작 실패)을 repsp가 고쳤다([reexec/repsp#88](https://github.com/reexec/repsp/issues/88), [reexec/repsp#89](https://github.com/reexec/repsp/issues/89), v0.0.41). 이 issue에서 `third_party/repsp`를 `dec18cb`(v0.0.41)로 다시 옮기고 측정을 갱신한다. 앱 코드 변경은 없다.

---

# Design: boot-path progress — repsp pin update and re-measurement (issue #3)

## 1. Requirements

* Issue #1's first boot stopped after 8 HLE calls on the unimplemented `sceImpose` `0x24FD7BCF`, before any file read and before a first frame ([`docs/analysis/boot.md`](../analysis/boot.md)).
* Boot-path HLE belongs to repsp, not to this repository (AGENTS.md: nothing inside `third_party` is changed here; needs go to repsp issues). repsp has merged:
  * [reexec/repsp#84](https://github.com/reexec/repsp/issues/84) (v0.0.39): `sceImposeGetLanguageMode`, UMD callbacks, 41 NID names.
  * [reexec/repsp#86](https://github.com/reexec/repsp/issues/86) (v0.0.40): `scePsmfPlayer`, loading of the disc PSMF and font modules, kernel mutexes, libc time, thread functions, `sceHprm`.
* This issue moves `third_party/repsp` to v0.0.40 (`1f4b1b7`), re-measures the boot and updates the analysis documents.

## 2. Changes

1. **Submodule**: `third_party/repsp` from `a218257` (v0.0.38) to `1f4b1b7` (v0.0.40). The psprecomp pin is unchanged, so `src/recomp_abi/` is unchanged.
2. **App**: unchanged. v0.0.40's new functions are registered by `repsp::hle::kernel::Register`, `ctrl::Register` and `mpeg::Register`, which the app already calls. There is no new HLE module.
3. **Documents**:
   * `docs/analysis/boot.md` is rewritten for v0.0.40: stopping point and class, stages reached, frames presented, ISO file reads, static coverage. Issue #1's measurement stays as a short history.
   * The pin in `THIRD_PARTY_NOTICES.md` and the static coverage numbers in `EXECUTABLE_DESIGN`.
   * Issue #1's design, work log and release notes are records of their time and stay unchanged.

## 3. Measurement

* Release build, straight from the ISO in `roms/`: headless for 600 and 1,800 vblanks, and windowed for at most a minute. `--save-dir`/`--crash-dir` point outside the repository.
* `python tools/import_coverage.py roms`.
* Repeating behaviour (retries, repeated saves) is recorded with counts and intervals.

## 4. Verification

1. Win64 Debug/Release builds with zero warnings in this repository's code; full CTest with generated code passes.
2. Measurements go into `boot.md` and the work log as the numbers came out.
3. `git status` shows no game data and no generated code.

## 5. Addendum: re-pin to v0.0.41

repsp fixed both stops found in the v0.0.40 measurement, the repeating autosave and the BGM start failure ([reexec/repsp#88](https://github.com/reexec/repsp/issues/88), [reexec/repsp#89](https://github.com/reexec/repsp/issues/89), v0.0.41). This issue moves `third_party/repsp` again, to `dec18cb` (v0.0.41), and updates the measurement. The app code is unchanged.
