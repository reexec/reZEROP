# 아키텍처 (ARCHITECTURE)

이 문서는 reZEROP 프로젝트의 레이어 구조, 컴포넌트 간 의존성, 재컴파일 파이프라인 및 실행 흐름을 정의합니다. 저장소 구조와 ABI 어댑터(`src/recomp_abi/`)는 [reexec/reDMP2](https://github.com/reexec/reDMP2)(v0.0.12, `fea8cfe`)에서 이식했습니다.

---

## 1. 레이어 구조 및 의존성 규칙

reZEROP는 엄격한 단방향 의존성 계층 구조를 따릅니다. 상위 레이어는 오직 직속 하위 레이어의 공개 인터페이스(public contract)만 참조하며, 하위 레이어는 상위 레이어의 존재나 타이틀 고유 정보를 알지 못합니다.

```mermaid
flowchart TD
    APP["앱 계층 (src/app/)<br/>rezerop 실행 파일: CLI 인자 파싱, 식별, 설정 UI, 오케스트레이션"]
    GAME["타이틀 계층 (src/game/zerop/)<br/>rezerop_game 라이브러리: zerop_profile, variants.json 식별"]
    RECOMP["재컴파일 계층 (src/game/zerop/recomp/generated/)<br/>rezerop_recomp (로컬 생성 C 코드)"]
    ABI["ABI 어댑터 (src/recomp_abi/)<br/>rezerop_recomp_abi: psprecomp ABI ↔ repsp recompiled contract"]
    REPSP["공유 런타임 (third_party/repsp)<br/>repsp::runtime, repsp::module, repsp::hle_*, repsp::recomp"]
    PLAT["플랫폼 계층 (repsp 내부)<br/>repsp::platform: Win32/Linux, 가상 메모리, SDL3"]

    APP --> GAME
    APP --> REPSP
    GAME --> RECOMP
    RECOMP --> ABI
    ABI --> REPSP
    REPSP --> PLAT
```

### 레이어별 역할

1. **`app` (`src/app/`, 타깃 `rezerop`)**:
   * 애플리케이션 진입점(`main.cpp`), 설정 파일(`settings.*`, `rezerop.ini`), 내부 설정 UI(`settings_ui.*`).
   * 명령줄 인자(`--variants`, `--lift-check`, `--headless`, `--renderer`, `--scale`, `--post-shader`, `--audio-latency-ms`, `--max-vblanks`, `--input-script`, `--save-dir`, `--dialog-answer`, `--codec-plugin`, `--no-codec-plugin`, `--crash-dir`, `--no-input-record`, `--debug-crash`, 게임 디렉터리 경로) 파싱.
   * `rezerop_game`의 `IdentifyGameDirectory`로 게임 디스크를 식별.
   * 생성 코드가 있을 때(`REZEROP_HAVE_RECOMP=1`) 디스크(ISO 파일 또는 폴더)를 `disc0:`/`umd0:`에 그대로 마운트하고(`KernelMount`, repsp #82), `repsp::platform::Initialize`, `LoadPrx`, repsp HLE 모듈(`kernel`, `ge`, `display`, `ctrl`, `dmac`, `audio`, `sascore`, `atrac`, `mpeg`, `utility`) 등록, `Scheduler::CreateThread("module_start")`와 `GuardedRun`으로 실행을 오케스트레이션.
2. **`game/zerop` (`src/game/zerop/`, 타깃 `rezerop_game`)**:
   * Pump It Up Zero Portable(`ULKS-46146`, 버전 `1.04`) 타이틀 고유 메타데이터와 프로파일(`include/rezerop/zerop_profile.h`).
   * `variants.json` 파싱 및 디스크 식별(`repsp::module::ParamSfo`, `repsp::runtime::ComputeSha1`). 디스크는 ISO9660 이미지(`repsp::module::IsoImage`로 그대로 읽음) 또는 `PSP_GAME/`을 담은 폴더입니다(`ReadDiscFile`).
3. **`recomp_abi` (`src/recomp_abi/`, 타깃 `rezerop_recomp_abi`)**:
   * `allegrexrecomp`가 생성한 C 코드가 호출하는 psprecomp ABI(`psp_cpu`, `psp_read*`, `psp_write*`, `psp_hle_call`, `psp_syscall`, VFPU 등)를 구현하여 repsp의 재컴파일 코드 계약(`include/repsp/recomp/guest_cpu.h`)에 연결합니다.
   * **repsp는 psprecomp에 의존하지 않으며**, 어댑터는 이 저장소에 있습니다(reDMP2에서 복사).
4. **`recomp` (`src/game/zerop/recomp/generated/` 또는 `-DREZEROP_GENERATED_DIR`, 타깃 `rezerop_recomp`)**:
   * `allegrexrecomp emit`으로 로컬에서 생성하는 C 구현체(`zerop_funcs_*.c` 등). 커밋하지 않습니다.
5. **`repsp` (`third_party/repsp`, 공유 서브모듈)**:
   * 타이틀 중립적인 PSP 런타임(`GuestMemory`, `NidRegistry`, `ParamSfo`, `GuardedRun`, HLE 모듈, SDL3/OpenGL 플랫폼 백엔드).

---

## 2. 재컴파일 파이프라인

```mermaid
flowchart LR
    ROM["정품 UMD 덤프<br/>(roms/*.iso, 그대로 읽음)"] --> REG["register_disc.py<br/>PARAM.SFO + SHA-1"]
    REG --> VAR["variants.json"]
    ROM --> LIFT["regenerate.py<br/>allegrexrecomp emit"]
    LIFT --> GEN["src/game/zerop/recomp/generated/"]
    GEN --> BUILD["CMake 타깃 빌드<br/>rezerop_recomp + rezerop_recomp_abi"]
```

1. **`register_disc.py`**: ISO(또는 디스크 폴더) 안의 `PARAM.SFO`에서 디스크 ID와 버전을 읽고 실행 파일(`BOOT.BIN`, 없으면 `EBOOT.BIN`)의 SHA-1을 계산해 `variants.json`에 등록합니다.
2. **`allegrexrecomp` (호스트 도구)**: `third_party/psprecomp/tools/allegrexrecomp` 소스에 `patches/psprecomp/` 패치를 빌드 디렉터리 복사본에 적용해 빌드합니다(submodule은 바꾸지 않음).
3. **`regenerate.py`**: lift 입력(`BOOT.BIN` 평문 ELF 우선)을 골라 ISO에서 `build/lift-input/<DISC_ID>/`로 꺼낸 뒤 `allegrexrecomp emit`을 실행합니다(디스크 폴더면 그 파일을 그대로 씁니다). PRX(`e_type 0xFFA0`)는 `lift.json`의 `base`(`0x08804000`)로 재배치하고, `ET_EXEC`는 첫 `PT_LOAD` 주소가 `base`와 같은지 검증합니다.

---

## 3. 디스크 식별 흐름

```mermaid
sequenceDiagram
    participant User as 사용자
    participant App as rezerop (main)
    participant Profile as zerop_profile
    participant SFO as repsp::module::ParamSfo
    participant Sha1 as repsp::runtime::Sha1

    User->>App: rezerop <game_dir>
    App->>Profile: IdentifyGameDirectory(game_dir, variants)
    Profile->>Profile: ISO 파일, 디스크 폴더, 또는 모음 폴더(*.iso, 디스크 폴더) 스캔
    Profile->>SFO: Parse(PSP_GAME/PARAM.SFO, ISO에서는 repsp::module::IsoImage로 읽음)
    SFO-->>Profile: DISC_ID, DISC_VERSION, TITLE
    Profile->>Sha1: ComputeSha1(BOOT.BIN 또는 EBOOT.BIN)
    Sha1-->>Profile: SHA-1
    Profile->>Profile: FindVariant(variants, ID, Version, SHA-1)
    alt 일치
        Profile-->>App: Success
    else 불일치 또는 오류
        Profile-->>App: Failure status (exit > 0)
    end
```

---

# Architecture (English)

This document describes reZEROP's layer structure, component dependencies, recompilation pipeline, and runtime flow. The repository layout and ABI adapter (`src/recomp_abi/`) are ported from [reexec/reDMP2](https://github.com/reexec/reDMP2) (v0.0.12, `fea8cfe`).

## 1. Layers and Dependency Rules

* **`app` (`src/app/`, target `rezerop`)**: Entry point (`main.cpp`), settings persistence (`settings.*`, `rezerop.ini`), Dear ImGui settings UI (`settings_ui.*`), CLI parsing, and orchestration. With generated code (`REZEROP_HAVE_RECOMP=1`) it initializes `repsp::platform`, loads the executable via `LoadPrx`, registers the repsp HLE modules, creates `module_start`, and runs `Scheduler::Run` under `GuardedRun`.
* **`game/zerop` (`src/game/zerop/`, target `rezerop_game`)**: Title profile (`ULKS-46146`, v1.04), variant identification, SFO parsing via repsp, and SHA-1 validation.
* **`recomp_abi` (`src/recomp_abi/`, target `rezerop_recomp_abi`)**: Adapter implementing the psprecomp ABI symbols and forwarding to repsp's lifter-neutral recompiled-code contract. repsp does not depend on psprecomp. Copied from reDMP2.
* **`recomp` (`src/game/zerop/recomp/generated/` or `-DREZEROP_GENERATED_DIR`, target `rezerop_recomp`)**: Locally generated C code produced by `allegrexrecomp emit`, never committed.
* **`repsp` (`third_party/repsp`)**: Shared title-neutral PSP runtime.

## 2. Recompilation Pipeline

1. `register_disc.py`: Reads `PARAM.SFO` and hashes the executable, from the ISO in place (or a disc folder), to register the disc into `variants.json`.
2. `allegrexrecomp`: Host tool built from `third_party/psprecomp` with `patches/psprecomp/` applied to a copy in the build directory.
3. `regenerate.py`: Selects the lift input, copies it out of the ISO to `build/lift-input/<DISC_ID>/` (a disc folder's file is used directly), and invokes `allegrexrecomp emit` into `src/game/zerop/recomp/generated/`. A PRX is relocated to `lift.json`'s `base` (`0x08804000`); an `ET_EXEC` must have its first `PT_LOAD` at `base`.

## 3. Disc Identification Flow

`rezerop` accepts an ISO image, a disc folder, or a collection folder (its `*.iso` files and disc folders), reads `PSP_GAME/PARAM.SFO` and the executable in place (`repsp::module::IsoImage` for images), and verifies them against `variants.json`; the disc is then mounted as `disc0:`/`umd0:` as it is (repsp #82). On a match it prints the identity (and boots when built with generated code); otherwise it prints diagnostics and exits with a non-zero code.
