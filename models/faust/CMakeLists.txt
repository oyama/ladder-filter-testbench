# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
testbench_set_model_namespace(faust_model)

add_library(faust_model INTERFACE)
target_include_directories(faust_model INTERFACE ${CMAKE_CURRENT_SOURCE_DIR})
target_compile_features(faust_model INTERFACE cxx_std_20)

# If the faust compiler is available, regenerate generated/ladder_filter.cpp
# whenever ladder_filter.dsp changes.  Without faust the pre-committed file is
# used as-is; the build continues normally.
find_program(FAUST_EXECUTABLE faust)
if(FAUST_EXECUTABLE)
    message(STATUS "FAUST found: ${FAUST_EXECUTABLE} — generated/ladder_filter.cpp will be regenerated from ladder_filter.dsp when the .dsp changes")
    set(_DSP    "${CMAKE_CURRENT_SOURCE_DIR}/ladder_filter.dsp")
    set(_GEN    "${CMAKE_CURRENT_SOURCE_DIR}/generated/ladder_filter.cpp")
    add_custom_command(
        OUTPUT  "${_GEN}"
        COMMAND "${FAUST_EXECUTABLE}"
                -lang cpp -cn FaustLadder -scn faust_interface -i
                "${_DSP}" -o "${_GEN}"
        DEPENDS "${_DSP}"
        COMMENT "Regenerating models/faust/generated/ladder_filter.cpp from ladder_filter.dsp"
        VERBATIM
    )
    # ALL ensures this target is part of every default build so the generated
    # file is always up-to-date before testbench is compiled.  The actual faust
    # invocation is skipped by CMake when the .dsp has not changed.
    add_custom_target(faust_codegen ALL DEPENDS "${_GEN}")
    add_dependencies(faust_model faust_codegen)
else()
    message(STATUS "FAUST not found — using pre-generated models/faust/generated/ladder_filter.cpp")
endif()
