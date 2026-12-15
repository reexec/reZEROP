# 부팅 측정과 정적 import 커버리지 (`ULKS-46146` v1.04)

이 문서는 부팅이 어디까지 가는지와 그 기준 상태를 기록한다. 최신 측정은 issue #3이다.

* 빌드: Release, repsp v0.0.42(`09b3630`), psprecomp `14749c1` + `patches/psprecomp/`. 코덱 플러그인 없음(영상은 검은 프레임, 음성은 무음).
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
    G --> H["AUTOSAVE 1회, SIZES"]
    H --> I["인트로 동영상<br/>STUDIO9.PMF, FREEVOLT.PMF"]
    I --> J["타이틀 화면 단계<br/>BGA/001.PMF + BGM (001.AT3)<br/>(입력 대기로 추정)"]
```

| 실행 | 결과 |
|---|---|
| `rezerop roms --headless --max-vblanks 600` | 분류 **(e) VBlank 한도**, 종료 코드 0, 표시 358. 첫 동영상, 정리, 세이브 생성 대화상자, 자동 저장 1회 |
| `rezerop roms --headless --max-vblanks 1800` | (e), 표시 1,563. 인트로 동영상 `STUDIO9`, `FREEVOLT`까지 |
| `rezerop roms --headless --max-vblanks 3600` | (e), 표시 3,285. 타이틀 화면 단계: 배경 동영상 `BGA/001.PMF`, BGM `USRDIR/AUDIO/001.AT3`(`sceAtracDecodeData` 562회, 무음 디코더) |
| `rezerop roms --renderer sw --max-vblanks 3600`(창 모드) | 헤드리스와 같다. (e), 표시 3,479 |
| `rezerop roms --max-vblanks 3000`(창 모드, OpenGL) | v0.0.42: 5회 모두 정상. (e), 표시 2,962~2,978(평균 간격 약 16.9 ms), 타이틀 화면 단계까지. v0.0.41까지는 첫 동영상 직후 멈췄다(§3) |

* 같은 vblank 수에서 표시 프레임과 반복 횟수가 실행마다 조금씩 다르다. 플레이어의 재생 시계가 호스트 시간을 따르기 때문이다.
* 게임이 출력하는 문자열(`guest stdout`): `Initial Loading Time`, `result = 0x80110307`(세이브 없음), `status:0x4`, `CMovie::Uninitialize()`, `thread_status = 0`, 대화상자 문구, `Size:758140`(저장), `result = 0x00000000`(저장 뒤 확인).
* 타이틀 화면 단계는 입력 없이 매 vblank에 가깝게 갱신되며 돈다. 입력을 기다리는 상태로 **추정**한다(화면은 확인하지 않았다).

## 2. 해결된 정지 지점 (repsp v0.0.41)

* **자동 저장 반복**([reexec/repsp#88](https://github.com/reexec/repsp/issues/88)): 게임의 장면 갱신 함수는 매 프레임 `sceUtilityMsgDialogGetStatus`를 부르고, `0`이면 마지막 대화상자 결과(yes)를 다시 처리해 저장을 요청한다(`0`~`4` 밖이면 건너뜀). repsp가 세이브 유틸리티가 끝난 뒤에도 `0`을 돌려줘서 저장이 반복됐다(1800 vblank에 189회). 유틸리티 대화상자 종류를 공유하게 바꿔 1회가 됐다.
* **BGM 시작 실패**([reexec/repsp#89](https://github.com/reexec/repsp/issues/89)): `001.AT3`(ATRAC3plus, `WAVE_FORMAT_EXTENSIBLE`)를 `sceAtracSetDataAndGetID`에 넘기면 `0x80630006`(알 수 없는 형식)을 받았다. repsp의 ATRAC3plus GUID 상수가 실제 파일의 바이트(`BF AA 23 E9 58 CB 71 44 …`)와 달랐다. 고친 뒤 이어서 닿은 `sceAtracGetSecondBufferInfo`, `sceAtracGetNextDecodePosition`도 구현됐다.

## 3. OpenGL 렌더러에서의 멈춤 (v0.0.42에서 해결, [reexec/repsp#91](https://github.com/reexec/repsp/issues/91))

아래는 v0.0.41까지의 기록이다. repsp #91이 텍스처 디코딩·해시를 유효한 게스트 메모리 구간으로 제한하고, 정지가 남긴 GL 락을 정지 경계에서 풀게 했다. repsp 측정에서 수정 직후 3회의 멈춤은 원인 미확정으로 남았고, 이 저장소의 v0.0.42 측정 5회에서는 나오지 않았다.


* 창 모드 OpenGL 렌더러에서는 동영상을 시작한 직후 `user_main` 게스트 스레드가 **접근 위반**으로 정지한다. 호스트 폴트 주소는 `0x12B04200002`이고, 512 MiB 게스트 창 기준으로 게스트 주소 `0x04200002`(2 MiB VRAM 바로 뒤)에 해당한다(창 기준 주소는 로그에 없어 **추정**). repsp 작업 트리에 임시 로그를 넣어 확인했고, 그 변경은 되돌렸다.
* 이어서 호스트 메인 스레드가 보고서를 만들다 `GetOpenGlStats`의 GL 락에서 영원히 기다린다. 정지가 SEH 예외(`RaiseException`)로 풀리면서 `LockGl()`의 `std::unique_lock` 소멸자가 실행되지 않아 GL 락이 잠긴 채 남은 것으로 **추정**한다. 그래서 정지 보고서가 나오지 않고 창 닫기에도 응답하지 않는다. 걸린 프로세스의 호스트 스택(Debug 빌드, `dbghelp` `StackWalk64`)에서 게스트 스레드를 돌리는 호스트 스레드는 없었고, 메인 스레드는 `LockGl` → `GetOpenGlStats` → `RunBoot`(`src/app/main.cpp:1132`)에서 기다리고 있었다.
* 동영상 프레임은 `GetVideoData`로 `0x04154000`(`sceGeEdramGetAddr()+0x154000`)에 쓰인다. 게임이 이 영역을 텍스처로 그릴 때 GL 백엔드가 선언된 텍스처 크기 전체(예: 512×512×4 = 1 MiB → `0x04254000`까지)를 읽어 VRAM 끝을 넘는다고 **추정**한다. 소프트웨어 렌더러에서는 일어나지 않는다.

## 4. ISO 파일 읽기 (**확인됨**)

* `scePsmfPlayer` HLE가 `disc0:/PSP_GAME/USRDIR/BGA/ENSIDE.PMF`를 ISO 이미지 마운트에서 2048바이트 pack 단위로 읽어 재생했다.
* `sceKernelLoadModule`이 `USRDIR/MODULE/*.PRX` 3개를 ISO에서 찾았다.
* 게스트 `sceIo*`로 세이브 확인과 BGM 파일(`USRDIR/AUDIO/001.AT3`, 578,184바이트를 한 번에 읽음)을 ISO에서 읽었다. `sce_lbn` 원시 섹터 접근은 아직 보지 못했다(**미확정**).
* 디스크의 `.PMF`는 337개다(`BGA/` 336개, `CREDIT.PMF`). 합계 1,412,313,088바이트, 가장 큰 파일 27,375,616바이트.

## 5. 정적 import 커버리지 (**확인됨**)

`python tools/import_coverage.py roms`(ISO에서 `BOOT.BIN`을 읽음), repsp v0.0.41(등록 NID 216개, 알려진 공개 이름 330개):

| 라이브러리 | 전체 | 구현 | 미구현 |
|---|---:|---:|---:|
| `ThreadManForUser` | 38 | 31 | 7 |
| `IoFileMgrForUser` | 18 | 9 | 9 |
| `sceNetAdhocctl` | 16 | 0 | 16 |
| `sceUtility` | 16 | 10 | 6 |
| `sceAtrac3plus` | 14 | 12 | 2 |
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
| **합계(26개 라이브러리)** | **205** | **133 (64.9%)** | **72 (35.1%)** |

미구현 72개:

* **커널**:
  * `ThreadManForUser` 7: `sceKernelCreateMbx`, `DeleteMbx`, `SendMbx`, `PollMbx`, `sceKernelPollSema`, `sceKernelWaitSemaCB`, `sceKernelDeleteCallback`
  * `IoFileMgrForUser` 9: `sceIoMkdir`, `sceIoRename`, `sceIoDopen`, `sceIoDread`, `sceIoDclose`, `sceIoRemove`, `sceIoChdir`, `sceIoChstat`, `sceIoRmdir`
  * `sceSuspendForUser` 2(`sceKernelPowerLock`/`Unlock`), `sceKernelPrintf`, `ModuleMgrForUser` `0x8F2DF740`(이름 미확인)
* **UMD·전원**: `sceUmdGetErrorStat`, `scePowerUnregisterCallback`
* **그래픽·소리**: `sceGeBreak`, `sceGeContinue`, `sceAudio` 3(`OutputPanned`, `ChangeChannelConfig`, `ChangeChannelVolume`), `sceAtrac3plus` 2(`GetBufferInfoForResetting`, `SetSecondBuffer`)
* **유틸리티**: `sceUtilityGetSystemParamString`, `sceUtilityMsgDialogAbort`, `sceUtilityNetconf*` 4
* **무선·애드혹**: `sceNet` 4, `sceNetAdhoc` 6, `sceNetAdhocctl` 16, `sceNetAdhocMatching` 10, `sceWlanDrv` 1

## 6. 진행 이력

| 시점 | repsp | 정지 지점 | 표시 |
|---|---|---|---:|
| issue #1 | v0.0.38 | HLE 8회 뒤 (a) `sceImpose` `0x24FD7BCF` | 0 |
| repsp #84 | v0.0.39 | 첫 프레임 뒤 `PSMF.PRX` 로드 거부(`0x80020148`) 재시도 반복 | 1 |
| repsp #86 | v0.0.40 | 동영상·세이브 확인 대화상자 통과 뒤 AUTOSAVE 반복 | 317 (600 vblank) |
| repsp #88·#89 / issue #3 | v0.0.41 | 정지 없음: 타이틀 화면 단계(배경 동영상 + BGM) | 3,285 (3600 vblank) |
| repsp #91 / issue #5 | v0.0.42 | 창 모드 OpenGL도 타이틀 화면 단계까지 | 약 2,970 (3000 vblank, 창 모드) |

* issue #1 측정의 세부: 게스트는 SDK 버전 `0x03050010`(3.50)을 알리고, 우선순위 `0x20`·스택 256 KiB의 `user_main`을 만들어 시작한 뒤, 사용자 파티션에서 5.5 MiB(`0x580000`, 유형 3)를 할당했다. 모듈 정보의 `$gp`는 `0x0`이고, 지금까지의 실행은 `$gp`가 0인 상태에서 정상 동작했다(게임이 `$gp`를 쓰지 않는지는 **미확정**).
* repsp #86 작업 로그는 디스크의 `.PMF`를 1,803개(5.8 GB)라고 적었다. 이는 디렉터리를 두 번 순회해 중복으로 센 값이고, 맞는 값은 §4의 337개다(repsp 다음 작업에서 정정).

## 7. 후속 제안

1. **관찰**: OpenGL 렌더러의 간헐 멈춤(repsp #91 작업 로그 §3)이 다시 나오면 repsp issue로 진단한다.
2. **이 저장소**: 입력 스크립트(`--input-script`)로 타이틀 화면 다음 단계(메뉴, 곡 선택, 플레이)를 측정한다.
3. **repsp issue**: 애드혹 "사용 불가" 최소 HLE(`sceNet*` 36개, `sceWlanDrv`)는 반복이 그 함수들에 닿을 때.
4. **repsp**: 이미 삭제된 플레이어에 대한 `scePsmfPlayerGetCurrentStatus` 경고가 동영상 사이에 수백 번 찍힌다(동작에는 문제 없음). 로그 양을 줄인다.
5. **이 저장소**: `lift_audit.py` 불일치 `jal 0x01888204`(`0x0889AC50`), `.text`의 나머지 9.5%, `sce_lbn` 사용을 부팅이 더 진행된 뒤 다시 측정한다.

---

# Boot measurement and static import coverage (`ULKS-46146` v1.04)

This document records how far the boot gets, and the setup it was measured with. The latest measurement is issue #3's.

* Build: Release, repsp v0.0.42 (`09b3630`), psprecomp `14749c1` with `patches/psprecomp/`. No codec plugin: video frames are black and audio is silent.
* Disc: the ISO in `roms/`, mounted as `disc0:`/`umd0:` without extraction.
* Logs, saves and crash output were kept outside the repository and not committed.

## 1. Boot progress (**confirmed**)

See the flowchart above: module start, language and UMD set-up, disc modules, save-data check, first video, movie teardown, save-creation dialog, one autosave, intro videos, then the title-screen stage.

* Headless, 600 vblanks: class **(e) VBlank limit**, exit code 0, 358 frames. Gets through the first video, its teardown, the save-creation dialog and one autosave.
* Headless, 1,800 vblanks: (e), 1,563 frames; through the intro videos `STUDIO9` and `FREEVOLT`.
* Headless, 3,600 vblanks: (e), 3,285 frames. Reaches the title-screen stage:
  * background video `BGA/001.PMF`;
  * BGM from `USRDIR/AUDIO/001.AT3`, with `sceAtracDecodeData` called 562 times through the silent decoder.
* Windowed with `--renderer sw`, 3,600 vblanks: as headless; (e), 3,479 frames.
* Windowed with OpenGL, `--max-vblanks 3000`: with v0.0.42 all 5 runs are normal: (e), 2,962–2,978 frames (mean interval about 16.9 ms), reaching the title-screen stage. Up to v0.0.41 it hung right after the first video (§3).
* Frame and repeat counts differ slightly between runs at the same vblank count, because the player's playback clock follows host time.
* The title-screen stage runs without input, updating close to every vblank. It is **inferred** to be waiting for input; the screen itself was not checked.

## 2. Stops resolved (repsp v0.0.41)

* **Repeating autosave** ([reexec/repsp#88](https://github.com/reexec/repsp/issues/88)):
  * The game's scene-update function calls `sceUtilityMsgDialogGetStatus` every frame. On `0` it re-handles the last dialog result (yes) and requests a save; outside `0`..`4` it skips that handling.
  * repsp kept returning `0` after the savedata utility finished, so the save repeated: 189 times in 1,800 vblanks.
  * With the utility dialog type now shared, it saves once.
* **BGM start failure** ([reexec/repsp#89](https://github.com/reexec/repsp/issues/89)):
  * `sceAtracSetDataAndGetID` on `001.AT3` (ATRAC3plus, `WAVE_FORMAT_EXTENSIBLE`) returned `0x80630006` (unknown format).
  * repsp's ATRAC3plus GUID constant did not match the bytes in real files (`BF AA 23 E9 58 CB 71 44 ...`).
  * After the fix, the next functions reached, `sceAtracGetSecondBufferInfo` and `sceAtracGetNextDecodePosition`, were implemented as well.

## 3. Hang with the OpenGL renderer (fixed in v0.0.42, [reexec/repsp#91](https://github.com/reexec/repsp/issues/91))

The record below covers up to v0.0.41. repsp #91 limits texture decoding and hashing to valid guest memory, and releases a GL lock left held by a stop at the stop boundary. Three hangs right after the fix in repsp's measurement remain unexplained; none occurred in this repository's 5 runs on v0.0.42.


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
* Guest `sceIo*` calls read the save check and the BGM file from the ISO; `USRDIR/AUDIO/001.AT3` (578,184 bytes) is read in one call.
* Raw `sce_lbn` sector access has not been seen yet (**unresolved**).
* The disc holds 337 `.PMF` files (336 in `BGA/`, plus `CREDIT.PMF`): 1,412,313,088 bytes in total, the largest 27,375,616 bytes.

## 5. Static import coverage (**confirmed**)

`tools/import_coverage.py roms` (reading `BOOT.BIN` from the ISO) against repsp v0.0.41 (216 registered NIDs, 330 known public names):

* **205** imported NIDs across 26 libraries: **133 implemented (64.9%)**, **72 missing (35.1%)**. Per-library counts are in the Korean table.
* Missing, by group:
  * Kernel: message boxes 4, `PollSema`, `WaitSemaCB`, `DeleteCallback`; 9 `IoFileMgrForUser` directory and file-management functions; `sceKernelPowerLock`/`Unlock`; `sceKernelPrintf`; `ModuleMgrForUser` `0x8F2DF740` (unnamed).
  * UMD and power: `sceUmdGetErrorStat`, `scePowerUnregisterCallback`.
  * Graphics and sound: `sceGeBreak`/`Continue`; `sceAudio` 3; `sceAtrac3plus` 2.
  * Utility: `GetSystemParamString`, `MsgDialogAbort`, netconf 4.
  * Wireless/ad-hoc: `sceNet*` 36 and `sceWlanDrv` 1.

## 6. History

| When | repsp | Stop | Frames |
|---|---|---|---:|
| issue #1 | v0.0.38 | (a) `sceImpose` `0x24FD7BCF` after 8 HLE calls | 0 |
| repsp #84 | v0.0.39 | after a first frame, `PSMF.PRX` load refused (`0x80020148`), retry loop | 1 |
| repsp #86 | v0.0.40 | past the video and save dialog, then repeated AUTOSAVE | 317 (600 vblanks) |
| repsp #88, #89 / issue #3 | v0.0.41 | no stop: title-screen stage (background video plus BGM) | 3,285 (3,600 vblanks) |
| repsp #91 / issue #5 | v0.0.42 | windowed OpenGL also reaches the title-screen stage | about 2,970 (3,000 vblanks, windowed) |

* Issue #1 details:
  * The guest declared SDK version `0x03050010` (3.50) and created and started `user_main` (priority `0x20`, 256 KiB stack).
  * It then allocated 5.5 MiB (`0x580000`, type 3) in the user partition.
  * The module info's `$gp` is `0x0`, and every run so far has worked with `$gp` at 0. Whether the game uses `$gp` is **unresolved**.
* repsp #86's work log counted 1,803 `.PMF` files (5.8 GB). That count was inflated by walking the directories twice; the correct count is the 337 in §4. It will be corrected in the next repsp task.

## 7. Proposed follow-ups

1. **Watch**: if the intermittent OpenGL hang (repsp #91 work log §3) recurs, diagnose it in a repsp issue.
2. **This repository**: measure past the title screen (menus, song select, play) with an input script (`--input-script`).
3. **repsp issue**: the "ad-hoc unavailable" minimal HLE (`sceNet*` 36, `sceWlanDrv`), once the loop reaches those functions.
4. **repsp**: hundreds of `scePsmfPlayerGetCurrentStatus` warnings for an already-deleted player between videos. Harmless, but the log volume should be reduced.
5. **This repository**, once boot progresses further: re-measure the `lift_audit.py` mismatch `jal 0x01888204` (`0x0889AC50`), the remaining 9.5% of `.text`, and `sce_lbn` use.
