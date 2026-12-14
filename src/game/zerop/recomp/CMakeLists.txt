if(REZEROP_RECOMP_SRCS)
    add_library(rezerop_recomp STATIC
        ${REZEROP_RECOMP_SRCS}
    )
    target_include_directories(rezerop_recomp PUBLIC
        $<BUILD_INTERFACE:${REZEROP_GENERATED_DIR}>
        $<BUILD_INTERFACE:${CMAKE_SOURCE_DIR}/third_party/psprecomp/include>
    )
    target_link_libraries(rezerop_recomp PUBLIC
        rezerop_recomp_abi
    )
    target_compile_definitions(rezerop_recomp PRIVATE PSPRECOMP_LOOP_HOOK)
    if(REZEROP_TRACE_GUEST)
        target_compile_definitions(rezerop_recomp PRIVATE PSPRECOMP_TRACE)
    endif()
    if(MSVC)
        target_compile_options(rezerop_recomp PRIVATE /W0 /MP /utf-8 /bigobj $<$<CONFIG:Release>:/Z7>)
        target_compile_definitions(rezerop_recomp PRIVATE _CRT_SECURE_NO_WARNINGS)
    else()
        target_compile_options(rezerop_recomp PRIVATE -w)
    endif()
endif()
