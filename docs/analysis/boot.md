# 첫 부팅 측정과 정적 import 커버리지 (`ULKS-46146` v1.04)

이 문서는 issue #1 단계 C의 측정을 기록한다. 기준 상태는 다음과 같다.

* 빌드: Release, repsp v0.0.38(`a218257`), psprecomp `14749c1` + `patches/psprecomp/`.
* 디스크: `roms/`의 ISO를 추출하지 않고 `disc0:`/`umd0:`에 마운트했다.
* 로그·세이브·크래시 출력은 저장소 밖에 두고 커밋하지 않았다.

## 1. 첫 부팅 (**확인됨**)

```mermaid
sequenceDiagram
    participant App as rezerop
    participant RT as repsp (kernel HLE)
    participant G as 게스트 코드 (lifted)
    App->>RT: ISO 마운트(disc0/umd0), LoadPrx(BOOT.BIN, 0x08804000)
    App->>G: module_start @ 0x088606B8
    G->>RT: SetCompiledSdkVersion, SetCompilerVersion
    G->>RT: CreateThread(0x088C64C8, entry 0x0886078C), StartThread
    G->>RT: AllocPartitionMemory(5.5 MiB), GetBlockHeadAddr
    G->>RT: CpuSuspendIntr, CpuResumeIntr
    G->>RT: sceImpose NID 0x24FD7BCF (미구현)
    RT-->>App: 정지 (분류 a)
```

| 실행 | 결과 |
|---|---|
| `rezerop roms --headless --max-vblanks 600` | 분류 **(a) Unimplemented non-kernel NID**, `sceImpose` `0x24FD7BCF`, 종료 코드 0, 렌더러 software, 표시 프레임 0, vblank 0 |
| `rezerop roms`(창 모드, 최대 1분) | 같은 지점에서 정지, 렌더러 OpenGL, 그리기 0, 표시 프레임 0. 첫 화면 없음 |

정지 전의 HLE 호출(`REPSP_HLE_TRACE=1`, 인자 4개와 반환값):

```text
SysMemUserForUser:sceKernelSetCompiledSdkVersion(0x03050010, ...) = 0
SysMemUserForUser:sceKernelSetCompilerVersion(0x00030306, ...) = 0
ThreadManForUser:sceKernelCreateThread(0x088C64C8, 0x0886078C, 0x20, 0x40000) = 0x7
ThreadManForUser:sceKernelStartThread(0x7, 0, 0, ...) = 0
SysMemUserForUser:sceKernelAllocPartitionMemory(2, 0x088C6510, 3, 0x580000) = 0x8
SysMemUserForUser:sceKernelGetBlockHeadAddr(0x8, ...) = 0x09906000
Kernel_Library:sceKernelCpuSuspendIntr(...) = 1
Kernel_Library:sceKernelCpuResumeIntr(1, ...) = 0x09906030
[HLE] Unimplemented NID call: 0x24FD7BCF
```

* 게스트는 SDK 버전 `0x03050010`(3.50)을 알리고, 우선순위 `0x20`·스택 256 KiB의 스레드를 만들어 시작한다. 이어서 사용자 파티션에서 5.5 MiB(`0x580000`, 유형 3 = 주소 지정)를 할당한다.
* 정지는 첫 파일 입출력 전이다. 그래서 ISO 파일 읽기와 `sce_lbn` 사용은 이 측정에서 드러나지 않았다(**미확정**).
* `0x24FD7BCF`는 공개 NID 목록에서 `sceImposeGetLanguageMode`로 알려져 있다(**추정**). repsp의 이름 표에는 없다(`import_coverage.py`에서 `unknown`). 언어 설정을 읽는 호출로 보이며, 시스템 언어(한국어)와 버튼 배치를 돌려주는 HLE가 필요하다.
* `lift-check`에서 본 모듈 정보의 `$gp`는 `0x0`이다. 위 호출들은 `$gp`가 0인 상태에서 정상 동작했다. 게임이 `$gp`를 쓰지 않는지, 스스로 설정하는지는 **미확정**이다.

## 2. 정적 import 커버리지 (**확인됨**)

`python tools/import_coverage.py roms`(ISO에서 `BOOT.BIN`을 읽음)로 `BOOT.BIN`의 import NID를 repsp v0.0.38이 등록한 HLE NID와 대조했다(repsp 등록 NID 179개, 알려진 공개 이름 283개).

| 라이브러리 | 전체 | 구현 | 미구현 |
|---|---:|---:|---:|
| `ThreadManForUser` | 38 | 24 | 14 |
| `IoFileMgrForUser` | 18 | 9 | 9 |
| `sceNetAdhocctl` | 16 | 0 | 16 |
| `sceUtility` | 16 | 10 | 6 |
| `sceAtrac3plus` | 14 | 10 | 4 |
| `scePsmfPlayer` | 12 | 0 | 12 |
| `sceNetAdhocMatching` | 10 | 0 | 10 |
| `sceGe_user` | 10 | 8 | 2 |
| `sceUmdUser` | 9 | 5 | 4 |
| `sceAudio` | 9 | 6 | 3 |
| `ModuleMgrForUser` | 7 | 6 | 1 |
| `UtilsForUser` | 7 | 3 | 4 |
| `sceNetAdhoc` | 6 | 0 | 6 |
| `SysMemUserForUser` | 6 | 5 | 1 |
| `sceDisplay` | 5 | 5 | 0 |
| `sceNet` | 4 | 0 | 4 |
| `StdioForUser` | 3 | 3 | 0 |
| `sceCtrl`, `sceMpeg`, `Kernel_Library`, `LoadExecForUser` | 각 2 | 각 2 | 0 |
| `scePower`, `sceSuspendForUser` | 각 2 | 1, 0 | 1, 2 |
| `sceImpose`, `sceWlanDrv`, `sceHprm` | 각 1 | 0 | 각 1 |
| **합계(26개 라이브러리)** | **205** | **103 (50.2%)** | **102 (49.8%)** |

미구현 NID(이름은 repsp 표의 것, 없으면 NID만):

* **커널 계열**:
  * `ThreadManForUser` 14: `sceKernelDeleteCallback`, `sceKernelPollSema`, `sceKernelWaitSemaCB`, `sceKernelExitDeleteThread`, `sceKernelGetThreadCurrentPriority`, 이름 없는 9개(`0xE9B3061E`, `0xF8170FBE`, `0xFFC36A14`, `0x0D81716A`, `0x6B30100F`, `0x8125221D`, `0x86255ADA`, `0xB011B11F`, `0xB7D098C6`)
  * `IoFileMgrForUser` 9: `sceIoMkdir`, `sceIoRename`, `sceIoDopen`, `sceIoDread`, `sceIoDclose`, `sceIoRemove`, `sceIoChdir`, `sceIoChstat`, `sceIoRmdir`
  * `UtilsForUser` 4: `sceKernelLibcGettimeofday`, `sceKernelLibcClock`, `sceKernelLibcTime`, `sceKernelDcacheWritebackRange`
  * `sceSuspendForUser` 2: `sceKernelPowerLock`, `sceKernelPowerUnlock`
  * `SysMemUserForUser` 1: `sceKernelPrintf`
  * `ModuleMgrForUser` 1: `0x8F2DF740`
* **UMD·전원·입력**:
  * `sceUmdUser` 4: `sceUmdGetErrorStat`, `sceUmdWaitDriveStatCB`, `sceUmdRegisterUMDCallBack`, `sceUmdUnRegisterUMDCallBack`
  * `scePowerUnregisterCallback`, `sceHprmReadLatch`, `sceImpose` `0x24FD7BCF`
* **그래픽·소리**:
  * `sceGe_user` 2: `sceGeBreak`, `sceGeContinue`
  * `sceAudio` 3: `sceAudioOutputPanned`, `sceAudioChangeChannelConfig`, `sceAudioChangeChannelVolume`
  * `sceAtrac3plus` 4: `sceAtracGetBufferInfoForResetting`, `0x83BF7AFD`, `0x83E85EA0`, `0xE23E3A35`
* **유틸리티**: `sceUtilityGetSystemParamString`, `0x4928BD96`, `sceUtilityNetconf*` 4개.
* **동영상**: `scePsmfPlayer` 12개 전부(디스크의 `LIBPSMFPLAYER.PRX`가 제공하는 라이브러리로 **추정**).
* **무선·애드혹**: `sceNet` 4, `sceNetAdhoc` 6, `sceNetAdhocctl` 16, `sceNetAdhocMatching` 10, `sceWlanDrv` 1(`0x0C622081`).

## 3. 후속 제안

1. **repsp issue**(첫 차단 지점): `sceImpose` `0x24FD7BCF`(`sceImposeGetLanguageMode`, **추정**). 이어서 부팅 경로에서 차례로 드러나는 커널 계열(`ThreadManForUser`, `IoFileMgrForUser` 디렉터리 함수, `UtilsForUser` 시간 함수, `sceSuspendForUser`)과 UMD 콜백. 측정하면서 하나씩 넓힌다.
2. **repsp issue**: `scePsmfPlayer` HLE 모듈(디스크 PRX를 NID 경계에서 대체). 곡 배경 영상(`BGA/*.PMF`, 424개)에 필요할 것으로 **추정**한다.
3. **repsp issue**: 무선·애드혹(`sceNet*`, `sceWlanDrv`)은 "애드혹 사용 불가"를 돌려주는 최소 HLE(reDMP2 설계의 방향과 같음).
4. **이 저장소**: `lift_audit.py` 불일치 `jal 0x01888204`(`0x0889AC50`), `.text` 커버리지 90.5%의 나머지, 실제 ISO 파일 읽기와 `sce_lbn` 사용을 부팅이 진행된 뒤 다시 측정한다.

---

# First boot measurement and static import coverage (`ULKS-46146` v1.04)

Issue #1 phase C measurement, with this setup:

* Build: Release, repsp v0.0.38 (`a218257`), psprecomp `14749c1` with `patches/psprecomp/`.
* Disc: the ISO in `roms/`, mounted as `disc0:`/`umd0:` without extraction.
* Logs, saves and crash output were kept outside the repository and not committed.

## 1. First boot (**confirmed**)

* `rezerop roms --headless --max-vblanks 600`:
  * stop class **(a) unimplemented non-kernel NID**, `sceImpose` `0x24FD7BCF`;
  * exit code 0, software renderer, 0 frames presented.
* Windowed (at most a minute): the same stop, OpenGL renderer, 0 draws, no first frame.
* Before the stop the guest:
  * declared SDK version `0x03050010` (3.50);
  * created and started a thread (priority `0x20`, 256 KiB stack);
  * allocated 5.5 MiB (`0x580000`, type 3 = at address) in the user partition;
  * suspended and resumed interrupts.
* The stop comes before any file I/O, so the title's ISO file reads and any `sce_lbn` use did not surface (**unresolved**).
* `0x24FD7BCF` is `sceImposeGetLanguageMode` in public NID lists (**inferred**; repsp's name table lacks it). It needs an HLE returning the system language (Korean) and button layout.
* The module info's `$gp` is `0x0` (`lift-check`), and the calls above worked with `$gp` at 0. Whether the game does not use `$gp`, or sets it itself, is **unresolved**.

## 2. Static import coverage (**confirmed**)

`tools/import_coverage.py roms` (reading `BOOT.BIN` from the ISO) against repsp v0.0.38 (179 registered NIDs, 283 known public names):

* **205** imported NIDs across 26 libraries: **103 implemented (50.2%)**, **102 missing (49.8%)**. Per-library counts and the missing NIDs are in the Korean section.
* Missing, by group:
  * Kernel: `ThreadManForUser` 14, `IoFileMgrForUser` 9 (directory functions, mkdir/rename/remove), `UtilsForUser` 4 (libc time, dcache), `sceSuspendForUser` 2, `sceKernelPrintf`, one `ModuleMgrForUser`.
  * UMD, power and input: UMD callbacks and error state (4), `scePowerUnregisterCallback`, `sceHprmReadLatch`, `sceImpose`.
  * Graphics and sound: `sceGeBreak`/`Continue`, `sceAudio` 3, `sceAtrac3plus` 4.
  * Utility: `sceUtilityGetSystemParamString`, one unnamed, netconf 4.
  * Video: all 12 of `scePsmfPlayer` (**inferred** to be the library the disc's `LIBPSMFPLAYER.PRX` provides).
  * Wireless/ad-hoc: `sceNet*` 36 in total, and `sceWlanDrv` 1.

## 3. Proposed follow-ups

1. **repsp issue** (first blocker): `sceImpose` `0x24FD7BCF` (`sceImposeGetLanguageMode`, **inferred**). Then the kernel-side functions and UMD callbacks the boot path reveals one by one, widening by measurement.
2. **repsp issue**: an `scePsmfPlayer` HLE module, replacing the disc PRX at the NID boundary. **Inferred** to be needed for the song background videos (`BGA/*.PMF`, 424 files).
3. **repsp issue**: wireless/ad-hoc (`sceNet*`, `sceWlanDrv`) as a minimal HLE reporting ad-hoc as unavailable (the direction taken in reDMP2's design).
4. **This repository**: re-measure, once boot progresses:
   * the `lift_audit.py` mismatch `jal 0x01888204` (`0x0889AC50`);
   * the remaining 9.5% of `.text`;
   * real ISO file reads and `sce_lbn` use.
