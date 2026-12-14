cmake_minimum_required(VERSION 3.25)

# Read project version from the VERSION file
file(STRINGS "${CMAKE_CURRENT_SOURCE_DIR}/VERSION" REZEROP_VERSION_STRING LIMIT_COUNT 1)
string(STRIP "${REZEROP_VERSION_STRING}" REZEROP_VERSION_STRING)

project(rezerop
    VERSION ${REZEROP_VERSION_STRING}
    DESCRIPTION "Native port of Pump It Up Zero Portable"
    LANGUAGES C CXX
)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Read lift base address from src/game/zerop/recomp/lift.json
set(REZEROP_LIFT_BASE "0x08804000")
if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/src/game/zerop/recomp/lift.json")
    file(READ "${CMAKE_CURRENT_SOURCE_DIR}/src/game/zerop/recomp/lift.json" REZEROP_LIFT_JSON)
    string(JSON REZEROP_LIFT_BASE_PARSED ERROR_VARIABLE REZEROP_LIFT_JSON_ERR GET "${REZEROP_LIFT_JSON}" "base")
    if(NOT REZEROP_LIFT_JSON_ERR AND REZEROP_LIFT_BASE_PARSED)
        set(REZEROP_LIFT_BASE "${REZEROP_LIFT_BASE_PARSED}")
    endif()
endif()

# 1. repsp integration (shared runtime)
option(REZEROP_CODEC_FFMPEG "Build and stage optional FFmpeg codec plugin" OFF)
set(REZEROP_REPSP_DIR "${CMAKE_CURRENT_SOURCE_DIR}/third_party/repsp" CACHE PATH "Path to repsp directory")
set(REPSP_BUILD_PROBES ON CACHE BOOL "Build repsp verification probes")
if(REZEROP_CODEC_FFMPEG)
    set(REPSP_CODEC_FFMPEG ON CACHE BOOL "Build optional dynamically loaded FFmpeg codec plugin" FORCE)
else()
    set(REPSP_CODEC_FFMPEG OFF CACHE BOOL "Build optional dynamically loaded FFmpeg codec plugin" FORCE)
endif()

add_subdirectory("${REZEROP_REPSP_DIR}" repsp)

# 2. Host tool: allegrexrecomp (patched in binary dir, leaving submodule untouched)
set(ALLEGREXRECOMP_ORIG_DIR "${CMAKE_CURRENT_SOURCE_DIR}/third_party/psprecomp/tools/allegrexrecomp")
set(ALLEGREXRECOMP_BUILD_DIR "${CMAKE_CURRENT_BINARY_DIR}/tools/allegrexrecomp")

file(REMOVE_RECURSE "${ALLEGREXRECOMP_BUILD_DIR}")
file(COPY "${ALLEGREXRECOMP_ORIG_DIR}/" DESTINATION "${ALLEGREXRECOMP_BUILD_DIR}")

find_package(Git REQUIRED)
set(ALLEGREXRECOMP_PATCHES
    "${CMAKE_CURRENT_SOURCE_DIR}/patches/psprecomp/0005-emit-trampoline.patch"
    "${CMAKE_CURRENT_SOURCE_DIR}/patches/psprecomp/0007-exec-scan-code-pointers.patch"
    "${CMAKE_CURRENT_SOURCE_DIR}/patches/psprecomp/0008-exec-scan-outside-text-bodies.patch"
    "${CMAKE_CURRENT_SOURCE_DIR}/patches/psprecomp/0009-tail-jump-import-return.patch"
    "${CMAKE_CURRENT_SOURCE_DIR}/patches/psprecomp/0010-exclude-import-stubs-from-funcs.patch"
    "${CMAKE_CURRENT_SOURCE_DIR}/patches/psprecomp/0011-lui-pair-reg-tracking.patch"
)

foreach(patch IN LISTS ALLEGREXRECOMP_PATCHES)
    execute_process(
        COMMAND "${GIT_EXECUTABLE}" --git-dir=/dev/null apply -p3 --ignore-space-change --ignore-whitespace --whitespace=nowarn "${patch}"
        WORKING_DIRECTORY "${ALLEGREXRECOMP_BUILD_DIR}"
        RESULT_VARIABLE patch_res
        OUTPUT_VARIABLE patch_out
        ERROR_VARIABLE patch_err
    )
    if(NOT patch_res EQUAL 0)
        message(FATAL_ERROR "Failed to apply patch ${patch}:\n${patch_err}\n${patch_out}")
    endif()
endforeach()

file(GLOB ALLEGREXRECOMP_SRCS CONFIGURE_DEPENDS
    "${ALLEGREXRECOMP_BUILD_DIR}/*.c"
    "${ALLEGREXRECOMP_BUILD_DIR}/crypto/*.c"
)
add_executable(allegrexrecomp ${ALLEGREXRECOMP_SRCS})
target_include_directories(allegrexrecomp PRIVATE "${ALLEGREXRECOMP_BUILD_DIR}")
if(MSVC)
    target_compile_options(allegrexrecomp PRIVATE /W3 /MP /utf-8)
    target_compile_definitions(allegrexrecomp PRIVATE _CRT_SECURE_NO_WARNINGS)
else()
    target_compile_options(allegrexrecomp PRIVATE -Wall -Wextra -Wno-unused-parameter)
    target_link_libraries(allegrexrecomp PRIVATE m)
endif()

# 3. psprecomp ABI adapter target
option(REZEROP_TRACE_GUEST "Enable guest function entry tracing (zero cost when OFF)" OFF)

add_library(rezerop_recomp_abi STATIC
    src/recomp_abi/cpu.c
    src/recomp_abi/mem.c
    src/recomp_abi/dispatch.c
    src/recomp_abi/trap.c
    src/recomp_abi/trace.c
    src/recomp_abi/exec_trace.cpp
    src/recomp_abi/vfpu.c
)
target_include_directories(rezerop_recomp_abi PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/src/recomp_abi>
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/third_party/psprecomp/include>
)
target_link_libraries(rezerop_recomp_abi PUBLIC
    repsp::recomp
    repsp::module
    repsp::runtime
)
if(MSVC)
    target_compile_options(rezerop_recomp_abi PRIVATE /W3 /MP /utf-8 $<$<CONFIG:Release>:/Z7>)
    target_compile_definitions(rezerop_recomp_abi PRIVATE _CRT_SECURE_NO_WARNINGS)
else()
    target_compile_options(rezerop_recomp_abi PRIVATE -Wall -Wextra -Wno-unused-parameter)
    target_link_libraries(rezerop_recomp_abi PRIVATE m)
endif()

# 4. Layer target: rezerop_game (title layer: profile, variant identification)
add_library(rezerop_game STATIC
    src/game/zerop/zerop_profile.cpp
)
target_include_directories(rezerop_game PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:include>
)
target_link_libraries(rezerop_game PUBLIC
    repsp::module
    repsp::runtime
)
repsp_apply_host_flags(rezerop_game)
if(MSVC)
    target_compile_options(rezerop_game PRIVATE $<$<CONFIG:Release>:/Z7>)
endif()

# 5. Generated recompiled game code library (conditional on generated/ presence)
set(REZEROP_GENERATED_DIR "${CMAKE_CURRENT_SOURCE_DIR}/src/game/zerop/recomp/generated"
    CACHE PATH "Directory containing generated recompiled C sources")
file(GLOB REZEROP_RECOMP_SRCS
    "${REZEROP_GENERATED_DIR}/*.c"
)

if(REZEROP_RECOMP_SRCS)
    add_subdirectory(src/game/zerop/recomp)
    set(REZEROP_HAVE_RECOMP ON)
else()
    set(REZEROP_HAVE_RECOMP OFF)
endif()

# 6. App target: rezerop (CLI executable: argument parsing, orchestration)
execute_process(
    COMMAND "${GIT_EXECUTABLE}" rev-parse --short HEAD
    WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
    OUTPUT_VARIABLE REZEROP_GIT_COMMIT
    OUTPUT_STRIP_TRAILING_WHITESPACE
    ERROR_QUIET
)
if(NOT REZEROP_GIT_COMMIT)
    set(REZEROP_GIT_COMMIT "unknown")
endif()

add_executable(rezerop
    src/app/main.cpp
    src/app/settings.cpp
    src/app/settings_ui.cpp
)
target_compile_definitions(rezerop PRIVATE
    REZEROP_VERSION="${REZEROP_VERSION_STRING}"
    REZEROP_BUILD_CONFIG="$<CONFIG>"
    REZEROP_GIT_COMMIT="${REZEROP_GIT_COMMIT}"
    REZEROP_LIFT_BASE=${REZEROP_LIFT_BASE}u
)
if(REZEROP_HAVE_RECOMP)
    target_compile_definitions(rezerop PRIVATE REZEROP_HAVE_RECOMP=1)
    if(REZEROP_TRACE_GUEST)
        target_compile_definitions(rezerop_recomp_abi PRIVATE REZEROP_TRACE_GUEST=1)
        target_compile_definitions(rezerop PRIVATE REZEROP_TRACE_GUEST=1)
    endif()
    target_link_libraries(rezerop PRIVATE rezerop_recomp rezerop_recomp_abi)
else()
    target_compile_definitions(rezerop PRIVATE REZEROP_HAVE_RECOMP=0)
endif()
target_link_libraries(rezerop PRIVATE
    rezerop_game
    repsp::codec
    repsp::hle_atrac
    repsp::hle_audio
    repsp::hle_ctrl
    repsp::hle_dmac
    repsp::hle_display
    repsp::hle_ge
    repsp::hle_kernel
    repsp::hle_mpeg
    repsp::hle_sascore
    repsp::hle_utility
    repsp::runtime
    repsp::platform
)
repsp_apply_host_flags(rezerop)
if(MSVC)
    target_compile_options(rezerop PRIVATE $<$<CONFIG:Release>:/Z7>)
    target_link_options(rezerop PRIVATE $<$<CONFIG:Release>:/DEBUG:FULL /OPT:REF /OPT:ICF>)
endif()
if(REZEROP_CODEC_FFMPEG)
    add_dependencies(rezerop repsp_codec_ffmpeg)
    add_custom_command(TARGET rezerop POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "$<TARGET_FILE:repsp_codec_ffmpeg>"
            "$<TARGET_FILE_DIR:rezerop>"
    )
    foreach(_ff_lib IN LISTS REPSP_FFMPEG_SHARED_LIBS)
        add_custom_command(TARGET rezerop POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E copy_if_different
                "${_ff_lib}"
                "$<TARGET_FILE_DIR:rezerop>"
        )
    endforeach()
endif()


# Relocation verification tool (cross-check repsp vs allegrexrecomp)
add_executable(reloc_check
    tests/reloc_check.cpp
)
target_link_libraries(reloc_check PRIVATE
    repsp::module
)
repsp_apply_host_flags(reloc_check)

# recomp_abi_probe (CI test, runs without game data)
add_executable(recomp_abi_probe
    tests/recomp_abi_probe.cpp
)
target_link_libraries(recomp_abi_probe PRIVATE
    rezerop_recomp_abi
    repsp::runtime
    repsp::platform
)
repsp_apply_host_flags(recomp_abi_probe)
add_test(NAME recomp_abi_probe COMMAND $<TARGET_FILE:recomp_abi_probe>)

# rezerop_settings_probe (settings file round-trip, malformed values, fallback)
add_executable(rezerop_settings_probe
    src/app/settings_probe.cpp
    src/app/settings.cpp
)
target_link_libraries(rezerop_settings_probe PRIVATE
    repsp::gpu
    repsp::platform
)
repsp_apply_host_flags(rezerop_settings_probe)
add_test(NAME rezerop_settings_probe COMMAND $<TARGET_FILE:rezerop_settings_probe>)

# 7. CTest and Smoke Tests
enable_testing()

# Smoke 1: No arguments -> non-zero exit code
add_test(NAME app_smoke_no_args COMMAND $<TARGET_FILE:rezerop>)
set_tests_properties(app_smoke_no_args PROPERTIES WILL_FAIL TRUE)

# Smoke 2: Non-existent directory -> non-zero exit code
add_test(NAME app_smoke_nonexistent_dir COMMAND $<TARGET_FILE:rezerop> "${CMAKE_CURRENT_BINARY_DIR}/nonexistent_dir_for_test")
set_tests_properties(app_smoke_nonexistent_dir PROPERTIES WILL_FAIL TRUE)

# Smoke 3: Directory missing PARAM.SFO -> non-zero exit code
add_test(NAME app_smoke_missing_sfo COMMAND $<TARGET_FILE:rezerop> "${CMAKE_CURRENT_SOURCE_DIR}/include")
set_tests_properties(app_smoke_missing_sfo PROPERTIES WILL_FAIL TRUE)

# Smoke 4: Directory with corrupt/invalid SFO -> exits with InvalidParamSfo (3)
set(INVALID_SFO_FIXTURE_DIR "${CMAKE_CURRENT_BINARY_DIR}/fixtures/invalid_sfo_game")
file(MAKE_DIRECTORY "${INVALID_SFO_FIXTURE_DIR}/PSP_GAME")
file(WRITE "${INVALID_SFO_FIXTURE_DIR}/PSP_GAME/PARAM.SFO" "INVALID_SFO_DATA")
add_test(NAME app_smoke_invalid_sfo
    COMMAND ${CMAKE_COMMAND}
        "-DCMD=$<TARGET_FILE:rezerop>"
        "-DARGS=${INVALID_SFO_FIXTURE_DIR}"
        "-DEXPECTED_CODE=3"
        "-DEXPECTED_REGEX=Failed to parse PARAM.SFO"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/cmake/check_exit_code.cmake"
)

# Smoke 5: Directory with valid SFO of unregistered DISC_ID -> exits with UnregisteredVariant (5)
set(UNREGISTERED_FIXTURE_DIR "${CMAKE_CURRENT_BINARY_DIR}/fixtures/unregistered_game")
file(MAKE_DIRECTORY "${UNREGISTERED_FIXTURE_DIR}/PSP_GAME/SYSDIR")
file(WRITE "${UNREGISTERED_FIXTURE_DIR}/PSP_GAME/SYSDIR/BOOT.BIN" "DUMMY_EXECUTABLE_CONTENT_FOR_SMOKE_TEST")
find_package(Python3 COMPONENTS Interpreter REQUIRED)
execute_process(
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/scripts/generate_synthetic_sfo.py"
            "${UNREGISTERED_FIXTURE_DIR}/PSP_GAME/PARAM.SFO"
            --disc-id "TEST00000"
            --disc-version "1.00"
            --title "Synthetic Test Game"
    RESULT_VARIABLE gen_res
)
if(NOT gen_res EQUAL 0)
    message(WARNING "Failed to generate synthetic SFO for smoke test")
endif()
add_test(NAME app_smoke_unregistered
    COMMAND ${CMAKE_COMMAND}
        "-DCMD=$<TARGET_FILE:rezerop>"
        "-DARGS=${UNREGISTERED_FIXTURE_DIR}"
        "-DEXPECTED_CODE=5"
        "-DEXPECTED_REGEX=Unregistered variant"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/cmake/check_exit_code.cmake"
)

# Smoke 5b: ISO9660 image of an unregistered disc, read in place -> UnregisteredVariant (5),
# and a collection folder holding only that image -> no registered main disc (2).
set(ISO_FIXTURE_DIR "${CMAKE_CURRENT_BINARY_DIR}/fixtures/iso_collection")
execute_process(
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/scripts/generate_synthetic_iso.py"
            "${ISO_FIXTURE_DIR}/synthetic.iso"
            --disc-id "TEST00001"
            --disc-version "1.00"
            --title "Synthetic ISO Game"
    RESULT_VARIABLE gen_iso_res
)
if(NOT gen_iso_res EQUAL 0)
    message(WARNING "Failed to generate synthetic ISO for smoke test")
endif()
add_test(NAME app_smoke_iso_unregistered
    COMMAND ${CMAKE_COMMAND}
        "-DCMD=$<TARGET_FILE:rezerop>"
        "-DARGS=${ISO_FIXTURE_DIR}/synthetic.iso"
        "-DEXPECTED_CODE=5"
        "-DEXPECTED_REGEX=Unregistered variant: DISC_ID=TEST00001"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/cmake/check_exit_code.cmake"
)
add_test(NAME app_smoke_iso_collection
    COMMAND ${CMAKE_COMMAND}
        "-DCMD=$<TARGET_FILE:rezerop>"
        "-DARGS=${ISO_FIXTURE_DIR}"
        "-DEXPECTED_CODE=2"
        "-DEXPECTED_REGEX=found discs: TEST00001"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/cmake/check_exit_code.cmake"
)

# Smoke 6: Registered roms (if present in local tree and registered in variants.json)
set(REZEROP_HAS_REGISTERED_VARIANT FALSE)
if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/src/game/zerop/recomp/variants.json")
    file(READ "${CMAKE_CURRENT_SOURCE_DIR}/src/game/zerop/recomp/variants.json" REZEROP_VARIANTS_CONTENT)
    string(FIND "${REZEROP_VARIANTS_CONTENT}" "\"disc_id\"" REZEROP_HAS_VARIANTS_POS)
    if(NOT REZEROP_HAS_VARIANTS_POS EQUAL -1)
        set(REZEROP_HAS_REGISTERED_VARIANT TRUE)
    endif()
endif()

# Resolve the main disc under roms/ (an ISO image read in place, or a disc folder)
# with the shared disc resolver. It prints a host path of the main executable;
# an executable inside an image is staged under the build tree.
set(REZEROP_ROMS_EXE "")
if(IS_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/roms" AND REZEROP_HAS_REGISTERED_VARIANT)
    execute_process(
        COMMAND "${Python3_EXECUTABLE}"
                "${CMAKE_CURRENT_SOURCE_DIR}/scripts/recomp/disc_resolver.py"
                --quiet
                --print-exe
                --stage-dir "${CMAKE_CURRENT_BINARY_DIR}/lift-input"
                --variants "${CMAKE_CURRENT_SOURCE_DIR}/src/game/zerop/recomp/variants.json"
                "${CMAKE_CURRENT_SOURCE_DIR}/roms"
        RESULT_VARIABLE _roms_resolve_res
        OUTPUT_VARIABLE _roms_resolve_out
        OUTPUT_STRIP_TRAILING_WHITESPACE
    )
    if(_roms_resolve_res EQUAL 0 AND EXISTS "${_roms_resolve_out}")
        set(REZEROP_ROMS_EXE "${_roms_resolve_out}")
    endif()
endif()

if(REZEROP_ROMS_EXE)
    add_test(NAME app_smoke_registered_roms COMMAND $<TARGET_FILE:rezerop> "${CMAKE_CURRENT_SOURCE_DIR}/roms" --variants "${CMAKE_CURRENT_SOURCE_DIR}/src/game/zerop/recomp/variants.json" --headless --save-dir "${CMAKE_CURRENT_BINARY_DIR}/test_savedata_smoke" --max-vblanks 10)
endif()

# Relocation cross-check (runs only when roms exist and the executable is a relocatable PRX, e_type 0xFFA0)
if(REZEROP_ROMS_EXE)
    file(READ "${REZEROP_ROMS_EXE}" REZEROP_BOOT_ELF_TYPE OFFSET 16 LIMIT 2 HEX)
    if(REZEROP_BOOT_ELF_TYPE STREQUAL "a0ff")
        add_test(NAME reloc_check_relocate
            COMMAND $<TARGET_FILE:allegrexrecomp> relocate
                    "${REZEROP_ROMS_EXE}"
                    "${REZEROP_LIFT_BASE}"
                    "${CMAKE_CURRENT_BINARY_DIR}/boot_reloc_allegrex.bin"
        )
        add_test(NAME reloc_check
            COMMAND $<TARGET_FILE:reloc_check>
                    "${REZEROP_ROMS_EXE}"
                    "${CMAKE_CURRENT_BINARY_DIR}/boot_reloc_allegrex.bin"
                    "${REZEROP_LIFT_BASE}"
        )
        set_tests_properties(reloc_check_relocate PROPERTIES FIXTURES_SETUP reloc_fixture)
        set_tests_properties(reloc_check PROPERTIES FIXTURES_REQUIRED reloc_fixture)

        add_test(NAME lift_invariance
            COMMAND "${Python3_EXECUTABLE}"
                    "${CMAKE_CURRENT_SOURCE_DIR}/scripts/check_lift_invariance.py"
                    --allegrexrecomp $<TARGET_FILE:allegrexrecomp>
                    --binary "${REZEROP_ROMS_EXE}"
                    --base "${REZEROP_LIFT_BASE}"
        )
    endif()
endif()

# Recompiled guest entry check (runs only when roms exist and recomp is built)
if(REZEROP_ROMS_EXE AND REZEROP_HAVE_RECOMP)
    add_test(NAME app_lift_check
        COMMAND $<TARGET_FILE:rezerop>
                "${CMAKE_CURRENT_SOURCE_DIR}/roms"
                --variants "${CMAKE_CURRENT_SOURCE_DIR}/src/game/zerop/recomp/variants.json"
                --lift-check
    )
endif()
