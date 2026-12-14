# 작업 로그: 부팅 경로 진행 (issue #3)

* 이슈: [#3](https://github.com/reexec/reZEROP/issues/3), repsp 쪽: [reexec/repsp#84](https://github.com/reexec/repsp/issues/84)(v0.0.39), [reexec/repsp#86](https://github.com/reexec/repsp/issues/86)(v0.0.40)
* 설계: [20261215-i003-boot-to-first-frame.md](../design/20261215-i003-boot-to-first-frame.md)
* 작업 지시: [20261215-i003-boot-to-first-frame.md](../work-orders/20261215-i003-boot-to-first-frame.md)
* 브랜치: `i003-boot-to-first-frame`(main `ef006f6`에서)

---

## 1. repsp 쪽 작업 (요약)

부팅 경로 HLE는 repsp에서 했다. 측정은 이 저장소를 로컬 repsp 작업 트리로 빌드한 별도 디렉터리(`REZEROP_REPSP_DIR`)에서 했고, 이 저장소의 추적 파일은 바꾸지 않았다.

* repsp #84(v0.0.39): `sceImposeGetLanguageMode`, UMD 콜백과 `sceUmdWaitDriveStatCB`, NID 이름 41개. 첫 프레임까지 갔고, 그 뒤 `PSMF.PRX` 로드 거부 재시도 반복에서 멈췄다.
* repsp #86(v0.0.40): 디스크 PSMF·폰트 모듈 로드, libc 시간, 커널 mutex, `sceHprm`, 스레드 함수 3개, `scePsmfPlayer` 12개. 첫 동영상을 ISO에서 재생하고 세이브 단계로 넘어갔다.

## 2. 이 저장소의 변경

* `third_party/repsp` `a218257`(v0.0.38) → `1f4b1b7`(v0.0.40). 앱 코드는 바꾸지 않았다(새 함수는 앱이 이미 부르는 `Register`들이 등록한다).
* 문서: `docs/analysis/boot.md` 재작성, `THIRD_PARTY_NOTICES.md` 고정점, `EXECUTABLE_DESIGN` §3, 분석 색인.

## 3. 측정 (세부: `boot.md`)

* 헤드리스 600 vblank: (e) 한도, 종료 코드 0, 표시 317. 동영상과 정리, 세이브 확인 대화상자까지.
* 헤드리스 1800 vblank: (e), 표시 1,074. 대화상자 뒤 AUTOSAVE가 189회 반복된다(`SavedataInitStart` 756회 호출, 192회 시작).
* 창 모드 소프트웨어 렌더러 1800 vblank: 헤드리스와 같다(표시 1,052, AUTOSAVE 183회).
* 창 모드 OpenGL: 동영상 직후 멈춘다.
  * 첫 실행에서 설정 오버레이가 Tab 입력으로 열렸다. 다시 실행해 오버레이 없이도 같은 지점에서 멈추는 것을 확인했다.
  * CPU 사용량 10초에 0.16초이고 창 닫기에 응답하지 않아, 바쁜 루프가 아니라 교착이다.
  * 호스트 스택(Debug 빌드, `dbghelp` `StackWalk64` 스크립트를 저장소 밖에서 실행): 메인 스레드가 `LockGl` → `GetOpenGlStats` → `RunBoot`에서 기다리고, 게스트 스레드를 돌리는 호스트 스레드는 없다.
  * repsp 작업 트리에 정지 사유를 바로 출력하는 임시 로그를 넣어 확인한 원인: `user_main` 접근 위반, 호스트 폴트 `0x12B04200002`(게스트 `0x04200002`로 **추정**, VRAM 바로 뒤). 임시 변경은 되돌렸다(`git checkout`).
* `import_coverage.py`: 205개 중 131개 구현(63.9%), 74개 미구현.

## 4. 바로잡은 것

* repsp #86 작업 로그의 "`.PMF` 1,803개(5.8 GB)"는 디렉터리를 두 번 순회한 중복 집계였다. 맞는 값은 337개, 1,412,313,088바이트다. repsp 다음 작업에서 정정한다.
* 이 저장소 `boot.md`(issue #1)의 "`BGA/*.PMF` 424개"도 맞지 않았다. `BGA/`의 `.PMF`는 336개이고, 새 `boot.md`에 반영했다.

## 5. 검증

* Win64 Debug / Release: 이 저장소 코드 경고 0, 생성 코드 포함 CTest **40/40**(각각).
* `git status`: 게임 데이터·생성 코드·세이브·로그 없음.

## 6. 후속 (`boot.md` §7)

1. repsp: 세이브 데이터 AUTOSAVE 반복(지금 첫 차단 지점).
2. repsp: OpenGL 렌더러의 VRAM 끝 너머 접근과, 정지가 GL 락을 쥔 채 풀려 호스트가 멈추는 문제.
3. repsp: 애드혹 "사용 불가" HLE(반복이 닿을 때).
4. 이 저장소: `jal 0x01888204`, `.text` 나머지 9.5%, `sce_lbn` 재측정.

## 7. v0.0.41로 다시 고정 (설계 §5)

* repsp #88(대화상자 종류 공유)과 #89(ATRAC3plus GUID, BGM 경로 함수 2개)가 v0.0.41(`dec18cb`)로 머지됐다. `third_party/repsp`를 그 커밋으로 옮겼다.
* Win64 Debug / Release: 이 저장소 코드 경고 0, CTest **40/40**(각각).
* 측정(세부: `boot.md` §1·§2):
  * 헤드리스 600 vblank: 표시 358, 자동 저장 1회.
  * 헤드리스 1800 vblank: 표시 1,563, 인트로 동영상까지.
  * 헤드리스 3600 vblank: 정지 없음, 표시 3,285, 타이틀 화면 단계(`BGA/001.PMF` + BGM `001.AT3`, `sceAtracDecodeData` 562회).
  * 창 모드 소프트웨어 렌더러 3600 vblank: 표시 3,479.
  * 창 모드 OpenGL: 첫 동영상 직후 멈춤이 그대로다.
* `import_coverage.py`: 205개 중 133개 구현(64.9%), 72개 미구현.
* 후속(`boot.md` §7): OpenGL 렌더러 문제(repsp), 입력 스크립트로 타이틀 화면 다음 측정(이 저장소).

---

# Work Log: boot-path progress (issue #3)

* Issue: [#3](https://github.com/reexec/reZEROP/issues/3); repsp side: [reexec/repsp#84](https://github.com/reexec/repsp/issues/84) (v0.0.39), [reexec/repsp#86](https://github.com/reexec/repsp/issues/86) (v0.0.40)
* Design: [20261215-i003-boot-to-first-frame.md](../design/20261215-i003-boot-to-first-frame.md)
* Work order: [20261215-i003-boot-to-first-frame.md](../work-orders/20261215-i003-boot-to-first-frame.md)
* Branch: `i003-boot-to-first-frame` (from main `ef006f6`)

---

## 1. repsp work (summary)

The boot-path HLE was done in repsp. Measurements used a separate build directory of this repository pointed at the local repsp working tree (`REZEROP_REPSP_DIR`); this repository's tracked files were not changed.

* repsp #84 (v0.0.39):
  * Added `sceImposeGetLanguageMode`, UMD callbacks with `sceUmdWaitDriveStatCB`, and 41 NID names.
  * The boot reached a first frame, then stopped in a `PSMF.PRX` load-refusal retry loop.
* repsp #86 (v0.0.40):
  * Added loading of the disc PSMF and font modules, libc time, kernel mutexes, `sceHprm`, three thread functions, and 12 `scePsmfPlayer` functions.
  * The first video played from the ISO, and the title moved on to the save stage.

## 2. Changes here

* `third_party/repsp`: `a218257` (v0.0.38) → `1f4b1b7` (v0.0.40). App code is unchanged; the new functions are registered by the `Register` calls the app already makes.
* Documents: rewrote `docs/analysis/boot.md`; updated the pin in `THIRD_PARTY_NOTICES.md`, `EXECUTABLE_DESIGN` §3 and the analysis index.

## 3. Measurements (details in `boot.md`)

* Headless, 600 vblanks: (e) limit, exit code 0, 317 frames. Gets through the video and its teardown to the save confirmation dialog.
* Headless, 1,800 vblanks: (e), 1,074 frames. After the dialog, AUTOSAVE repeats 189 times (`SavedataInitStart` called 756 times, 192 starts).
* Windowed with the software renderer, 1,800 vblanks: as headless (1,052 frames, 183 autosaves).
* Windowed with OpenGL: hangs right after the video.
  * On the first run the settings overlay opened from a Tab input. A rerun without the overlay hung at the same point.
  * CPU use was 0.16 s over 10 s and the window did not respond to close, so this is a deadlock, not a busy loop.
  * Host stacks (Debug build, a `dbghelp` `StackWalk64` script run outside the repository): the main thread waits in `LockGl` → `GetOpenGlStats` → `RunBoot`, and no host thread is running a guest thread.
  * Cause, found with a temporary stop-reason log line in the repsp working tree: an access violation in `user_main` at host fault `0x12B04200002`, **inferred** to be guest `0x04200002`, just past VRAM. The temporary change was reverted (`git checkout`).
* `import_coverage.py`: 131 of 205 implemented (63.9%), 74 missing.

## 4. Corrections

* repsp #86's work log says "1,803 `.PMF` files (5.8 GB)". That count was inflated by walking the directories twice. The correct values are 337 files and 1,412,313,088 bytes. It will be corrected in the next repsp task.
* This repository's issue #1 `boot.md` said "424 `BGA/*.PMF`". That was also wrong: `BGA/` holds 336 `.PMF` files, now reflected in the new `boot.md`.

## 5. Verification

* Win64 Debug / Release: zero warnings in this repository's code; CTest **40/40** each, with generated code.
* `git status`: no game data, generated code, saves or logs.

## 6. Follow-ups (`boot.md` §7)

1. repsp: the repeating AUTOSAVE, the first blocker now.
2. repsp: the OpenGL renderer's access past the end of VRAM, and the host hang when a stop unwinds while holding the GL lock.
3. repsp: the "ad-hoc unavailable" HLE, once the loop reaches it.
4. This repository: re-measure `jal 0x01888204`, the remaining 9.5% of `.text`, and `sce_lbn`.

## 7. Re-pin to v0.0.41 (design §5)

* repsp #88 (shared dialog type) and #89 (ATRAC3plus GUID, two BGM-path functions) were merged as v0.0.41 (`dec18cb`), and `third_party/repsp` now points at that commit.
* Win64 Debug / Release: zero warnings in this repository's code; CTest **40/40** each.
* Measurements (details in `boot.md` §1 and §2):
  * headless, 600 vblanks: 358 frames, one autosave;
  * headless, 1,800 vblanks: 1,563 frames, through the intro videos;
  * headless, 3,600 vblanks: no stop, 3,285 frames, title-screen stage (`BGA/001.PMF` plus BGM `001.AT3`, `sceAtracDecodeData` 562 times);
  * windowed with the software renderer, 3,600 vblanks: 3,479 frames;
  * windowed with OpenGL: still hangs right after the first video.
* `import_coverage.py`: 133 of 205 implemented (64.9%), 72 missing.
* Follow-ups (`boot.md` §7): the OpenGL renderer problem (repsp); measuring past the title screen with an input script (this repository).
