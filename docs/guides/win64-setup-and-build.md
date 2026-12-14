# Win64 개발 환경 구축 및 빌드 가이드 (Win64 Setup and Build Guide)

이 문서는 Windows 10/11 64비트 환경에서 reZEROP 프로젝트를 클론하고, 빌드 및 CTest 검증을 수행하는 절차를 설명합니다.

---

## 1. 사전 필수 소프트웨어

1. **Visual Studio 2022** (버전 17.0 이상):
   * 설치 시 워크로드: **C++를 사용한 데스크톱 개발(Desktop development with C++)** 선택
   * 포함 구성요소: MSVC v143 C++ x64/x86 빌드 도구, Windows 10/11 SDK, C++용 CMake 도구
2. **Git**: Git for Windows
3. **Python**: Python 3.10 이상 (표준 라이브러리만 사용)

---

## 2. 저장소 클론 및 서브모듈 초기화

```powershell
git clone https://github.com/reexec/reZEROP.git
cd reZEROP
git submodule update --init --recursive
```

---

## 3. CMakePresets를 이용한 빌드

### Debug 구성 빌드

```powershell
cmake --preset win64-debug
cmake --build build/win64-debug --config Debug
```

### Release 구성 빌드

```powershell
cmake --preset win64-release
cmake --build build/win64-release --config Release
```

또는 제공되는 배치/PowerShell 스크립트를 사용하여 한 번에 빌드 및 테스트를 실행할 수 있습니다:

```bat
scripts\build_win64.bat [Debug|Release] [ffmpeg] [notest]
```

* `ffmpeg`: 선택적 FFmpeg 코덱 플러그인(`repsp_codec_ffmpeg.dll`, 동영상·ATRAC3+ 디코딩)을 함께 빌드하고, 첫 실행 시 고정된 LGPL 공유 빌드를 `third_party/repsp/third_party/_ffmpeg`에 받습니다.
* `notest`: 빌드 후 CTest 실행을 건너뜁니다.

```powershell
.\scripts\build_win64.ps1 -Config Debug
```

---

## 4. CTest 검증 실행

```powershell
ctest --test-dir build/win64-debug -C Debug --output-on-failure
```

다음 검증 항목들이 통과해야 합니다:
* `app_smoke_no_args`: 인자 없이 실행 시 비정상 종료 확인
* `app_smoke_nonexistent_dir`: 존재하지 않는 경로 거부 확인
* `app_smoke_missing_sfo`: PARAM.SFO 없는 디렉터리 거부 확인
* `app_smoke_invalid_sfo`: 손상된 PARAM.SFO 거부 확인
* `app_smoke_unregistered`: 등록되지 않은 디스크 거부 확인
* `recomp_abi_probe`, `rezerop_settings_probe` 및 `repsp` 공유 런타임 검증 프로브

---

## 5. 게임 데이터 등록 및 실행

정품 UMD의 덤프(ISO)를 추출하지 않고 그대로 `roms/`에 둔 후 실행합니다(추출한 디스크 폴더도 받습니다). 디스크 모음 폴더(`roms`)와 개별 디스크 폴더(`roms/ULKS46146`) 모두 지원합니다:

```powershell
# 1. variants.json에 디스크 정보 등록 (roms에 디스크가 하나면 첫 등록도 roms로)
python scripts/recomp/register_disc.py roms

# 2. C 코드 재생성
python scripts/recomp/regenerate.py roms

# 3. 디스크 식별 및 실행 (roms 또는 ISO 파일 경로)
.\build\win64-debug\Debug\rezerop.exe roms
```

---

# Win64 Setup and Build Guide (English)

This guide walks through cloning, building, testing, and running reZEROP on 64-bit Windows.

## 1. Prerequisites

* Visual Studio 2022 with Desktop development with C++
* Git for Windows
* Python 3.10+

## 2. Setup & Build

```powershell
git clone https://github.com/reexec/reZEROP.git
cd reZEROP
git submodule update --init --recursive

cmake --preset win64-debug
cmake --build build/win64-debug --config Debug
ctest --test-dir build/win64-debug -C Debug --output-on-failure
```

Or use `scripts\build_win64.bat [Debug|Release] [ffmpeg] [notest]` (`ffmpeg` downloads the pinned LGPL shared build once and builds the optional codec plugin; `notest` skips CTest).

## 3. Disc Registration & Running

Put the UMD dump (ISO) under `roms/` as it is, without extracting it (extracted disc folders are accepted too). Both `roms` and the ISO path work:
```powershell
python scripts/recomp/register_disc.py roms
python scripts/recomp/regenerate.py roms
.\build\win64-debug\Debug\rezerop.exe roms
```
