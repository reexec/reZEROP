# 부팅 측정과 정적 import 커버리지 (`ULKS-46146` v1.04)

이 문서는 부팅이 어디까지 가는지와 그 기준 상태를 기록한다. 최신 측정은 issue #3이다.

* 빌드: Release, repsp v0.0.40(`1f4b1b7`), psprecomp `14749c1` + `patches/psprecomp/`. 코덱 플러그인 없음(영상은 검은 프레임, 음성은 무음).
* 디스크: `roms/`의 ISO를 추출하지 않고 `disc0:`/`umd0:`에 마운트했다.
* 로그·세이브·크래시 출력은 저장소 밖에 두고 커밋하지 않았다.

## 1. 부팅 진행 (**확인됨**)

```mermaid
flowchart TD
    A["module_start<br/>SDK 3.50, user_main thread, 5.5 MiB"] --> B["언어 설정, UMD 활성화·콜백<br/>sceImpose, sceUmd*"]
    B --> C["디스크 모듈 로드<br/>PSMF.PRX, LIBPSMFPLAYER.PRX, LIBFONT.PRX"]
    C --> D["세이브 데이터 확인<br/>SIZES, LOAD → 0x80110307 (없음)"]
    D --> E["첫 동영상<br/>BGA/ENSIDE.PMF, 약 5초"]
    E --> F["CMovie::Uninitialize<br/>플레이어 스레드 정리"]
    F --> G["세이브 생성 확인 대화상자<br/>(자동 응답 yes)"]
    G --> H["AUTOSAVE 반복<br/>(멈춤 지점)"]
```

| 실행 | 결과 |
|---|---|
| `rezerop roms --headless --max-vblanks 600` | 분류 **(e) VBlank 한도**, 종료 코드 0, 표시 317. 동영상 재생과 정리, 세이브 확인 대화상자까지 |
| `rezerop roms --headless --max-vblanks 1800` | (e), 종료 코드 0, 표시 1,074. 대화상자 뒤 `sceUtilitySavedataInitStart(AUTOSAVE)`가 반복된다(189회 시작, 매번 결과 0, 819,208바이트 기록) |
| `rezerop roms --renderer sw --max-vblanks 1800`(창 모드) | 헤드리스와 같다. (e), 표시 1,052, AUTOSAVE 183회 |
| `rezerop roms --max-vblanks 3000`(창 모드, OpenGL) | **멈춤**: 동영상 시작 직후 게스트가 정지하고 호스트가 응답하지 않는다(§3) |

* 같은 vblank 수에서 표시 프레임과 반복 횟수가 실행마다 조금씩 다르다. 플레이어의 재생 시계가 호스트 시간을 따르기 때문이다.
* 게임이 출력하는 문자열(`guest stdout`): `Initial Loading Time`, `result = 0x80110307`(세이브 없음), `status:0x4`, `CMovie::Uninitialize()`, `thread_status = 0`, 대화상자 문구, 저장마다 `Size:758140`.

## 2. 세이브 데이터 반복 (**확인됨** / 원인 **미확정**)

* 1800 vblank 실행에서 `sceUtilitySavedataInitStart`는 756회 불렸고, 그중 192회가 실제로 시작됐다(SIZES 1, LOAD 1, AUTOLOAD 1, AUTOSAVE 189). 나머지 564회는 시작 로그가 없으며, 앞의 작업이 진행 중일 때의 호출로 **추정**한다.
* `SavedataGetStatus` 772회, `SavedataUpdate` 191회, `SavedataShutdownStart` 191회, 기록 154,830,312바이트.
* 게임은 저장이 끝났다고 판단하지 못하고 다시 저장하는 것으로 보인다. repsp `sceUtility` 세이브 상태 머신(상태 전이, 결과 구조체 필드)의 문제로 **추정**한다. 후속 repsp issue로 넘긴다.

## 3. OpenGL 렌더러에서의 멈춤 (**확인됨** / 원인 **추정**)

* 창 모드 OpenGL 렌더러에서는 동영상을 시작한 직후 `user_main` 게스트 스레드가 **접근 위반**으로 정지한다. 호스트 폴트 주소는 `0x12B04200002`이고, 512 MiB 게스트 창 기준으로 게스트 주소 `0x04200002`(2 MiB VRAM 바로 뒤)에 해당한다(창 기준 주소는 로그에 없어 **추정**). repsp 작업 트리에 임시 로그를 넣어 확인했고, 그 변경은 되돌렸다.
* 이어서 호스트 메인 스레드가 보고서를 만들다 `GetOpenGlStats`의 GL 락에서 영원히 기다린다. 정지가 SEH 예외(`RaiseException`)로 풀리면서 `LockGl()`의 `std::unique_lock` 소멸자가 실행되지 않아 GL 락이 잠긴 채 남은 것으로 **추정**한다. 그래서 정지 보고서가 나오지 않고 창 닫기에도 응답하지 않는다. 걸린 프로세스의 호스트 스택(Debug 빌드, `dbghelp` `StackWalk64`)에서 게스트 스레드를 돌리는 호스트 스레드는 없었고, 메인 스레드는 `LockGl` → `GetOpenGlStats` → `RunBoot`(`src/app/main.cpp:1132`)에서 기다리고 있었다.
* 동영상 프레임은 `GetVideoData`로 `0x04154000`(`sceGeEdramGetAddr()+0x154000`)에 쓰인다. 게임이 이 영역을 텍스처로 그릴 때 GL 백엔드가 선언된 텍스처 크기 전체(예: 512×512×4 = 1 MiB → `0x04254000`까지)를 읽어 VRAM 끝을 넘는다고 **추정**한다. 소프트웨어 렌더러에서는 일어나지 않는다.

## 4. ISO 파일 읽기 (**확인됨**)

* `scePsmfPlayer` HLE가 `disc0:/PSP_GAME/USRDIR/BGA/ENSIDE.PMF`를 ISO 이미지 마운트에서 2048바이트 pack 단위로 읽어 재생했다.
* `sceKernelLoadModule`이 `USRDIR/MODULE/*.PRX` 3개를 ISO에서 찾았다.
* 게스트 `sceIoOpen` 3회, `sceIoRead` 91회, `sceIoLseek` 82회, `sceIoWrite` 766회(1800 vblank; 경로는 INFO 로그에 없다). `sce_lbn` 원시 섹터 접근은 아직 보지 못했다(**미확정**).
* 디스크의 `.PMF`는 337개다(`BGA/` 336개, `CREDIT.PMF`). 합계 1,412,313,088바이트, 가장 큰 파일 27,375,616바이트.

## 5. 정적 import 커버리지 (**확인됨**)

`python tools/import_coverage.py roms`(ISO에서 `BOOT.BIN`을 읽음), repsp v0.0.40(등록 NID 214개, 알려진 공개 이름 330개):

| 라이브러리 | 전체 | 구현 | 미구현 |
|---|---:|---:|---:|
| `ThreadManForUser` | 38 | 31 | 7 |
| `IoFileMgrForUser` | 18 | 9 | 9 |
| `sceNetAdhocctl` | 16 | 0 | 16 |
| `sceUtility` | 16 | 10 | 6 |
| `sceAtrac3plus` | 14 | 10 | 4 |
| `scePsmfPlayer` | 12 | 12 | 0 |
| `sceNetAdhocMatching` | 10 | 0 | 10 |
| `sceGe_user` | 10 | 8 | 2 |
| `sceUmdUser` | 9 | 8 | 1 |
| `sceAudio` | 9 | 6 | 3 |
| `ModuleMgrForUser` | 7 | 6 | 1 |
| `UtilsForUser` | 7 | 7 | 0 |
| `sceNetAdhoc` | 6 | 0 | 6 |
| `SysMemUserForUser` | 6 | 5 | 1 |
| `sceDisplay` | 5 | 5 | 0 |
| `sceNet` | 4 | 0 | 4 |
| `StdioForUser` | 3 | 3 | 0 |
| `sceCtrl`, `sceMpeg`, `Kernel_Library`, `LoadExecForUser` | 각 2 | 각 2 | 0 |
| `scePower`, `sceSuspendForUser` | 각 2 | 1, 0 | 1, 2 |
| `sceImpose`, `sceHprm` | 각 1 | 각 1 | 0 |
| `sceWlanDrv` | 1 | 0 | 1 |
| **합계(26개 라이브러리)** | **205** | **131 (63.9%)** | **74 (36.1%)** |

미구현 74개:

* **커널**:
  * `ThreadManForUser` 7: `sceKernelCreateMbx`, `DeleteMbx`, `SendMbx`, `PollMbx`, `sceKernelPollSema`, `sceKernelWaitSemaCB`, `sceKernelDeleteCallback`
  * `IoFileMgrForUser` 9: `sceIoMkdir`, `sceIoRename`, `sceIoDopen`, `sceIoDread`, `sceIoDclose`, `sceIoRemove`, `sceIoChdir`, `sceIoChstat`, `sceIoRmdir`
  * `sceSuspendForUser` 2(`sceKernelPowerLock`/`Unlock`), `sceKernelPrintf`, `ModuleMgrForUser` `0x8F2DF740`(이름 미확인)
* **UMD·전원**: `sceUmdGetErrorStat`, `scePowerUnregisterCallback`
* **그래픽·소리**: `sceGeBreak`, `sceGeContinue`, `sceAudio` 3(`OutputPanned`, `ChangeChannelConfig`, `ChangeChannelVolume`), `sceAtrac3plus` 4(`GetBufferInfoForResetting`, `SetSecondBuffer`, `GetSecondBufferInfo`, `GetNextDecodePosition`)
* **유틸리티**: `sceUtilityGetSystemParamString`, `sceUtilityMsgDialogAbort`, `sceUtilityNetconf*` 4
* **무선·애드혹**: `sceNet` 4, `sceNetAdhoc` 6, `sceNetAdhocctl` 16, `sceNetAdhocMatching` 10, `sceWlanDrv` 1

## 6. 진행 이력

| 시점 | repsp | 정지 지점 | 표시 |
|---|---|---|---:|
| issue #1 | v0.0.38 | HLE 8회 뒤 (a) `sceImpose` `0x24FD7BCF` | 0 |
| repsp #84 | v0.0.39 | 첫 프레임 뒤 `PSMF.PRX` 로드 거부(`0x80020148`) 재시도 반복 | 1 |
| repsp #86 / issue #3 | v0.0.40 | 동영상·세이브 확인 대화상자 통과 뒤 AUTOSAVE 반복 | 317 (600 vblank) |

* issue #1 측정의 세부: 게스트는 SDK 버전 `0x03050010`(3.50)을 알리고, 우선순위 `0x20`·스택 256 KiB의 `user_main`을 만들어 시작한 뒤, 사용자 파티션에서 5.5 MiB(`0x580000`, 유형 3)를 할당했다. 모듈 정보의 `$gp`는 `0x0`이고, 지금까지의 실행은 `$gp`가 0인 상태에서 정상 동작했다(게임이 `$gp`를 쓰지 않는지는 **미확정**).
* repsp #86 작업 로그는 디스크의 `.PMF`를 1,803개(5.8 GB)라고 적었다. 이는 디렉터리를 두 번 순회해 중복으로 센 값이고, 맞는 값은 §4의 337개다(repsp 다음 작업에서 정정).

## 7. 후속 제안

1. **repsp issue**: 세이브 데이터 AUTOSAVE 반복(§2). 지금 진행을 막는 첫 지점이다.
2. **repsp issue**: OpenGL 렌더러의 VRAM 끝 너머 접근(§3)과, 정지가 GL 락을 쥔 채 풀려 호스트가 멈추는 문제. 창 모드 기본 렌더러에서 재현되므로 우선순위가 높다.
3. **repsp issue**: 애드혹 "사용 불가" 최소 HLE(`sceNet*` 36개, `sceWlanDrv`)는 반복이 그 함수들에 닿을 때.
4. **이 저장소**: `lift_audit.py` 불일치 `jal 0x01888204`(`0x0889AC50`), `.text`의 나머지 9.5%, `sce_lbn` 사용을 부팅이 더 진행된 뒤 다시 측정한다.

---

# Boot measurement and static import coverage (`ULKS-46146` v1.04)

This document records how far the boot gets, and the setup it was measured with. The latest measurement is issue #3's.

* Build: Release, repsp v0.0.40 (`1f4b1b7`), psprecomp `14749c1` with `patches/psprecomp/`. No codec plugin: video frames are black and audio is silent.
* Disc: the ISO in `roms/`, mounted as `disc0:`/`umd0:` without extraction.
* Logs, saves and crash output were kept outside the repository and not committed.

## 1. Boot progress (**confirmed**)

See the flowchart above: module start, language and UMD set-up, disc modules, save-data check, first video, movie teardown, save-creation dialog, then the repeating autosave.

* `rezerop roms --headless --max-vblanks 600`: class **(e) VBlank limit**, exit code 0, 317 frames. Gets through video playback and teardown to the save confirmation dialog.
* `--headless --max-vblanks 1800`: (e), exit code 0, 1,074 frames. After the dialog, `sceUtilitySavedataInitStart(AUTOSAVE)` repeats: 189 starts, each returning 0 and writing 819,208 bytes.
* Windowed with `--renderer sw --max-vblanks 1800`: as headless. (e), 1,052 frames, 183 autosaves.
* Windowed with OpenGL, `--max-vblanks 3000`: **hangs**. The guest stops right after the video starts, and the host stops responding (§3).
* Frame and repeat counts differ slightly between runs at the same vblank count, because the player's playback clock follows host time.
* Strings the game prints (`guest stdout`):
  * `Initial Loading Time`;
  * `result = 0x80110307` (no save);
  * `status:0x4`, `CMovie::Uninitialize()`, `thread_status = 0`;
  * the dialog text;
  * `Size:758140` on every save.

## 2. Repeating save (**confirmed**; cause **unresolved**)

* In the 1,800-vblank run `sceUtilitySavedataInitStart` was called 756 times, and 192 of those calls actually started (SIZES 1, LOAD 1, AUTOLOAD 1, AUTOSAVE 189). The other 564 have no start log; they are **inferred** to be calls made while the previous operation was still running.
* Other counts: `SavedataGetStatus` 772, `SavedataUpdate` 191, `SavedataShutdownStart` 191; 154,830,312 bytes written.
* The game appears not to recognise that a save finished, so it saves again. **Inferred** to be a problem in repsp's `sceUtility` save state machine (status transitions, result-struct fields). This goes to a repsp issue.

## 3. Hang with the OpenGL renderer (**confirmed**; cause **inferred**)

* With the windowed OpenGL renderer, the `user_main` guest thread stops on an **access violation** right after the video starts.
  * The host fault address is `0x12B04200002`. Relative to the 512 MiB guest window, that is guest address `0x04200002`, just past the 2 MiB VRAM. The window base is not logged, so the mapping is **inferred**.
  * This was found with a temporary log line in the repsp working tree, since reverted.
* The host main thread then waits forever on the GL lock in `GetOpenGlStats` while building its report.
  * **Inferred** cause: the stop unwinds as an SEH exception (`RaiseException`), so the `std::unique_lock` destructor in `LockGl()` never runs and the GL lock stays held.
  * As a result no stop report appears, and the window does not respond to close.
* Host stacks of the hung process (Debug build, `dbghelp` `StackWalk64`):
  * no host thread was running a guest thread;
  * the main thread was waiting in `LockGl` → `GetOpenGlStats` → `RunBoot` (`src/app/main.cpp:1132`).
* `GetVideoData` writes video frames to `0x04154000` (`sceGeEdramGetAddr()+0x154000`).
  * When the game draws that area as a texture, the GL backend is **inferred** to read the whole declared texture size: for example 512×512×4 = 1 MiB, reaching `0x04254000`, past the end of VRAM.
  * The software renderer does not do this.

## 4. ISO file reads (**confirmed**)

* The `scePsmfPlayer` HLE read `disc0:/PSP_GAME/USRDIR/BGA/ENSIDE.PMF` from the ISO image mount in 2048-byte packs and played it.
* `sceKernelLoadModule` found the three `USRDIR/MODULE/*.PRX` files in the ISO.
* In the 1,800-vblank run the guest called `sceIoOpen` 3 times, `sceIoRead` 91, `sceIoLseek` 82 and `sceIoWrite` 766. The paths are not in the INFO log.
* Raw `sce_lbn` sector access has not been seen yet (**unresolved**).
* The disc holds 337 `.PMF` files (336 in `BGA/`, plus `CREDIT.PMF`): 1,412,313,088 bytes in total, the largest 27,375,616 bytes.

## 5. Static import coverage (**confirmed**)

`tools/import_coverage.py roms` (reading `BOOT.BIN` from the ISO) against repsp v0.0.40 (214 registered NIDs, 330 known public names):

* **205** imported NIDs across 26 libraries: **131 implemented (63.9%)**, **74 missing (36.1%)**. Per-library counts are in the Korean table.
* Missing, by group:
  * Kernel: message boxes 4, `PollSema`, `WaitSemaCB`, `DeleteCallback`; 9 `IoFileMgrForUser` directory and file-management functions; `sceKernelPowerLock`/`Unlock`; `sceKernelPrintf`; `ModuleMgrForUser` `0x8F2DF740` (unnamed).
  * UMD and power: `sceUmdGetErrorStat`, `scePowerUnregisterCallback`.
  * Graphics and sound: `sceGeBreak`/`Continue`; `sceAudio` 3; `sceAtrac3plus` 4.
  * Utility: `GetSystemParamString`, `MsgDialogAbort`, netconf 4.
  * Wireless/ad-hoc: `sceNet*` 36 and `sceWlanDrv` 1.

## 6. History

| When | repsp | Stop | Frames |
|---|---|---|---:|
| issue #1 | v0.0.38 | (a) `sceImpose` `0x24FD7BCF` after 8 HLE calls | 0 |
| repsp #84 | v0.0.39 | after a first frame, `PSMF.PRX` load refused (`0x80020148`), retry loop | 1 |
| repsp #86 / issue #3 | v0.0.40 | past the video and save dialog, then repeated AUTOSAVE | 317 (600 vblanks) |

* Issue #1 details:
  * The guest declared SDK version `0x03050010` (3.50) and created and started `user_main` (priority `0x20`, 256 KiB stack).
  * It then allocated 5.5 MiB (`0x580000`, type 3) in the user partition.
  * The module info's `$gp` is `0x0`, and every run so far has worked with `$gp` at 0. Whether the game uses `$gp` is **unresolved**.
* repsp #86's work log counted 1,803 `.PMF` files (5.8 GB). That count was inflated by walking the directories twice; the correct count is the 337 in §4. It will be corrected in the next repsp task.

## 7. Proposed follow-ups

1. **repsp issue**: the repeating AUTOSAVE (§2), the first blocker now.
2. **repsp issue**: the OpenGL renderer's access past the end of VRAM (§3), and the host hang when a stop unwinds while holding the GL lock. High priority, since it reproduces with the default windowed renderer.
3. **repsp issue**: the "ad-hoc unavailable" minimal HLE (`sceNet*` 36, `sceWlanDrv`), once the loop reaches those functions.
4. **This repository**, once boot progresses further: re-measure the `lift_audit.py` mismatch `jal 0x01888204` (`0x0889AC50`), the remaining 9.5% of `.text`, and `sce_lbn` use.
