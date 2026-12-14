# reZEROP

Pump It Up Zero Portable(한국판, `ULKS-46146`, 디스크 버전 1.04, [redump.org #4015](http://redump.org/disc/4015/))를 에뮬레이터 없이 Win64 및 Linux x64에서 네이티브로 실행하는 정적 재컴파일(static recompilation) 및 디컴파일 오픈소스 프로젝트입니다. 저장소 구조, 규칙, ABI 어댑터 및 앱 골격은 [reexec/reDMP2](https://github.com/reexec/reDMP2)(v0.0.12, `fea8cfe`)에서 이식했습니다.

---

## 프로젝트 개요

이 프로젝트는 원본 PSP UMD의 Allegrex MIPS 코드를 C 코드로 정적으로 재컴파일(lift)하고, 사람이 읽을 수 있는 C/C++ 코드로 점진적으로 디컴파일하여 네이티브 바이너리로 실행합니다.

* **재컴파일(Recompilation)**: [sp00nznet/psprecomp](https://github.com/sp00nznet/psprecomp)의 `allegrexrecomp` 도구를 호스트 도구로 빌드하여 원본 ELF의 기계어 코드를 기계적으로 C로 변환합니다.
* **디컴파일(Decompilation)**: 변환된 C 함수를 사람이 유지보수 가능한 C/C++로 하나씩 대체하며 원본 동작과의 동등성을 검증합니다.
* **PSP 런타임 및 플랫폼 백엔드**: 재사용 가능한 공유 PSP 런타임 라이브러리인 [reexec/repsp](https://github.com/reexec/repsp)를 통해 가상 메모리 관리, NID 임포트 디스패치, HLE(시스템 콜/OS 라이브러리), SDL3 기반 플랫폼 계층(창, 입력, 오디오)을 제공받습니다.

```mermaid
flowchart TD
    APP["앱: rezerop<br/>인자 처리, 게임 식별, 오케스트레이션"]
    GAME["타이틀 계층: rezerop_game<br/>프로파일, variants.json 식별"]
    RECOMP["재컴파일 코드: rezerop_recomp (로컬 생성)<br/>lifted C (generated/)"]
    ABI["ABI 어댑터: rezerop_recomp_abi<br/>psprecomp ABI ↔ repsp 계약"]
    REPSP["공유 런타임: repsp<br/>GuestMemory, NidRegistry, HLE, 플랫폼(SDL3)"]

    APP --> GAME
    APP --> REPSP
    GAME --> RECOMP
    RECOMP --> ABI
    ABI --> REPSP
```

> [!IMPORTANT]
> **게임 데이터 미포함 안내**: 이 저장소에는 ISO, `BOOT.BIN`, `EBOOT.BIN`, PRX 모듈, 그래픽/음원 자산 등 일체의 저작권 보호 대상 원본 게임 데이터가 포함되어 있지 않습니다. 사용자는 직접 소유한 정품 UMD 미디어의 덤프(ISO 이미지)를 `roms/`에 제공해야 합니다.

---

## 빌드 방법

### 사전 요구사항

* **Windows**:
  * Visual Studio 2022 (v17) C++ 데스크톱 개발 워크로드 (또는 Build Tools 2022)
  * CMake 3.25 이상
  * Python 3.10 이상
* **Linux (Ubuntu 24.04)**:
  * GCC 13+ 또는 Clang 16+
  * CMake 3.25+, Ninja
  * SDL3 의존 라이브러리 (ALSA, PulseAudio, X11, Wayland, OpenGL/EGL 개발 패키지)

### 서브모듈 초기화

```bash
git submodule update --init --recursive
```

### Windows (Win64) 빌드

```powershell
cmake --preset win64-debug
cmake --build build/win64-debug --config Debug
ctest --test-dir build/win64-debug -C Debug --output-on-failure

# 또는 제공되는 빌드 스크립트 사용
.\scripts\build_win64.ps1 -Config Debug
```

### Linux (x64) 빌드

```bash
cmake --preset linux-x64-debug
cmake --build build/linux-x64-debug
ctest --test-dir build/linux-x64-debug --output-on-failure

# 또는 제공되는 빌드 스크립트 사용
./scripts/build_linux.sh Debug
```

---

## 실행 및 파이프라인 사용법

### 1. 디스크 덤프 배치 및 등록

덤프한 UMD 이미지(ISO)를 그대로 `roms/`에 둡니다. 추출할 필요가 없습니다. 파일 이름은 자유이며, 디스크는 ISO 안의 `PARAM.SFO`로 식별합니다:

```text
roms/
└─ <덤프 이름>.iso      ULKS-46146 (1.04)
```

모음 폴더(`roms`), ISO 파일 경로, 추출한 디스크 폴더(`PSP_GAME/`를 담은 폴더) 모두 받습니다. `variants.json`에 등록합니다(`roms`에 디스크가 하나뿐이면 첫 등록도 `roms`로 됩니다):

```powershell
python scripts/recomp/register_disc.py roms
```

### 2. C 코드 재생성 (Lifting)

```powershell
python scripts/recomp/regenerate.py roms
```

lift 입력 실행 파일은 ISO에서 읽어 `build/lift-input/`에 둔 뒤 `allegrexrecomp`에 넘깁니다. 생성된 C 소스 파일들은 `src/game/zerop/recomp/generated/`에 배치되며, Git 추적에서 자동으로 제외됩니다. 생성 코드를 반영하려면 CMake를 다시 구성(configure)합니다.

### 3. 게임 실행 및 식별 검증

```powershell
.\build\win64-debug\Debug\rezerop.exe roms
```

### 단축키, 내부 설정 메뉴, `rezerop.ini`

* **단축키**
  * `Tab` 또는 게임패드 `LT+RT+Y`: 내부 설정 메뉴(OpenGL 렌더러 전용) 열기/닫기. 메뉴가 열린 동안 게임 입력은 차단됩니다.
  * 게임패드 `LT+RT+L3+R3` (1초 누르기): 게임 종료
  * `Alt+1..6`: 창 크기를 `480x272`의 1~6배로 조절
  * `Alt+Enter` 또는 창 더블클릭(메뉴 창 밖): 테두리 없는 전체화면 토글
  * `Ctrl+1..8`: OpenGL 내부 렌더링 해상도(1x~8x) 변경
* **내부 설정 메뉴**: `Info`(빌드·게임·OpenGL·메모리 정보), `Graphics`(렌더링 배율·창 크기·전체화면·VSync·화면 비율·출력 필터·MSAA·텍스처 필터링·화면 셰이더·통계 창 표시 항목), `Input`(키보드·게임패드 매핑표 및 단축키 안내)과 드래그 가능한 통계 그래프 창(FPS, 메모리, GPU 메모리)을 제공합니다.
* **설정 파일 (`rezerop.ini`)**: 실행 파일 옆에 저장하며, 해당 폴더에 쓸 수 없으면 사용자 데이터 폴더(`GetUserDataDirectory("rezerop")`)에 저장합니다. `--scale`, `--renderer`, `--post-shader <id>` 명령줄 옵션과 `REZEROP_POST_SHADER` 환경 변수가 파일보다 우선하며, 해당 실행에만 적용됩니다.
* **진단 환경 변수 (기본 꺼짐)**: `REZEROP_MEM_DUMP=<경로>`와 `REZEROP_MEM_DUMP_VBLANK=<vblank>`를 함께 지정하면 지정한 vblank에 게스트 유저 RAM(`0x08800000`, 24 MiB)을 1회 파일로 기록합니다.

---

## 플랫폼 지원 현황

| 플랫폼 | 아키텍처 | 상태 | 비고 |
|---|---|---|---|
| Windows | x64 (Win64) | **부트스트랩 진행 중** | 1차 개발 플랫폼, Visual Studio 2022 |
| Linux | x64 | **CI 구성됨** | Ubuntu 24.04, GCC/Clang + Ninja |
| Windows | x86 (Win32) | 계획됨 | |
| Linux | x86 | 계획됨 | |
| Web | WebAssembly | 계획됨 | Emscripten 및 WebGL 기반 |
| Android | ARM64 | 계획됨 | NDK 기반 |

---

## 라이선스 및 상표 고지

* **소스 코드 라이선스**: 이 프로젝트의 자체 소스 코드는 [MIT License](LICENSE)에 따라 배포됩니다.
* **서드파티 라이선스**: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 참조하십시오.
* **상표권 고지**: `Pump It Up Zero Portable` 및 관련 상표, 로고, 저작물은 안다미로(ANDAMIRO)의 등록 상표 또는 자산입니다. 이 프로젝트는 순수 오픈소스 리버스 엔지니어링 및 보존 목적의 비공식 연구 프로젝트이며, 권리자와 어떠한 제휴나 후원 관계도 없습니다.

---

# reZEROP (English)

An open-source static recompilation and decompilation project to run Pump It Up Zero Portable (Korea build, `ULKS-46146`, disc version 1.04, [redump.org #4015](http://redump.org/disc/4015/)) natively on Win64 and Linux x64 without an emulator. The repository layout, rules, ABI adapter, and application skeleton are ported from [reexec/reDMP2](https://github.com/reexec/reDMP2) (v0.0.12, `fea8cfe`).

## Overview

reZEROP lifts the Allegrex MIPS code from the original PSP UMD into C and incrementally replaces lifted functions with human-readable, verified C/C++ code.

* **Recompilation**: Uses `allegrexrecomp` from [sp00nznet/psprecomp](https://github.com/sp00nznet/psprecomp) as a host tool to mechanically lift MIPS code into C.
* **Decompilation**: Progressively replaces lifted functions with maintainable C/C++ while verifying behavioral equivalence.
* **PSP Runtime & Platform**: Backed by the shared portable PSP runtime [reexec/repsp](https://github.com/reexec/repsp) for memory management, NID dispatch, HLE syscalls, and SDL3 platform backends.

## Game Data Notice

**No copyrighted game data is included.** Users must provide their own dump (an ISO image) of legitimate UMD media in `roms/`.

## Building

```bash
git submodule update --init --recursive

# Win64
cmake --preset win64-debug
cmake --build build/win64-debug --config Debug
ctest --test-dir build/win64-debug -C Debug --output-on-failure

# Linux x64
cmake --preset linux-x64-debug
cmake --build build/linux-x64-debug
ctest --test-dir build/linux-x64-debug --output-on-failure
```

## Running

Put the UMD dump (ISO) as it is under `roms/`; nothing is extracted. Any file name works; the disc is identified by the `PARAM.SFO` inside it. The collection folder (`roms`), an ISO path, or an extracted disc folder are all accepted:

1. Register disc: `python scripts/recomp/register_disc.py roms` (with a single disc in `roms`, this works for the first registration too)
2. Generate lifted C: `python scripts/recomp/regenerate.py roms` (then re-run CMake configure)
3. Run: `./build/win64-debug/Debug/rezerop roms`

### Shortcuts, In-Game Menu, and `rezerop.ini`

* **Shortcuts**: `Tab` or gamepad `LT+RT+Y` toggles the Dear ImGui settings menu (OpenGL renderer only); gamepad `LT+RT+L3+R3` (hold 1 s) quits; `Alt+1..6` resizes the window to 1x..6x of `480x272`; `Alt+Enter` or a double click toggles borderless fullscreen; `Ctrl+1..8` sets the OpenGL internal rendering scale.
* **In-Game Menu**: `Info` (build, game, OpenGL, memory), `Graphics` (render scale, window scale, fullscreen, VSync, aspect ratio, output filter, MSAA, texture filtering, screen shader, stats toggles), `Input` (keyboard/gamepad mapping and shortcut reference), plus a draggable stats overlay (FPS, process memory, GPU memory).
* **Settings File (`rezerop.ini`)**: Saved next to the executable, falling back to the user data directory if not writable. Command-line options (`--scale`, `--renderer`, `--post-shader <id>`) and `REZEROP_POST_SHADER` override the file for that run without overwriting it.
* **Diagnostics (off by default)**: Setting both `REZEROP_MEM_DUMP=<path>` and `REZEROP_MEM_DUMP_VBLANK=<vblank>` dumps guest user RAM (`0x08800000`, 24 MiB) once at the target vblank.

## License & Trademark Notice

Licensed under the MIT License. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Pump It Up Zero Portable and related marks are trademarks or property of ANDAMIRO. This project is unofficial and not affiliated with or endorsed by the rights holders.
