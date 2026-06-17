# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
testbench_set_model_namespace(teensy_model)

add_library(teensy_model STATIC
    ${CMAKE_CURRENT_SOURCE_DIR}/lib/Teensy/filter_ladder.cpp
)

set(TESTBENCH_TEENSY_AUDIO_BLOCK_SAMPLES 1 CACHE STRING
    "Audio block size used by the Teensy AudioStream stub")

target_include_directories(teensy_model PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}          # ladder_filter.hpp
    ${CMAKE_CURRENT_SOURCE_DIR}/stubs    # Arduino.h, AudioStream.h, arm_math.h
    ${CMAKE_CURRENT_SOURCE_DIR}/lib/Teensy  # filter_ladder.h
)

target_compile_definitions(teensy_model PUBLIC
    AUDIO_BLOCK_SAMPLES=${TESTBENCH_TEENSY_AUDIO_BLOCK_SAMPLES}
)

target_compile_features(teensy_model PUBLIC cxx_std_20)
