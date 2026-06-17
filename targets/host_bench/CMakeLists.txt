# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
cmake_minimum_required(VERSION 3.22)
project(ladder_filter_targets_host LANGUAGES CXX)

set(REPO_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../..")
include("${REPO_ROOT}/cmake/testbench_register_model.cmake")
set(TESTBENCH_DARSANA2026_REPO
  "${REPO_ROOT}/../ladder-filter-testbench-model-darsana2026"
  CACHE PATH "Path to the private darsana2026 model repository")

add_subdirectory("${REPO_ROOT}/models/daisy" "${CMAKE_BINARY_DIR}/targets_models_daisy")
set(TESTBENCH_TEENSY_AUDIO_BLOCK_SAMPLES 128 CACHE STRING
  "Audio block size used by the Teensy AudioStream stub for host benchmarks" FORCE)
add_subdirectory("${REPO_ROOT}/models/teensy" "${CMAKE_BINARY_DIR}/targets_models_teensy")

add_executable(host_bench main.cpp)
target_include_directories(host_bench PRIVATE
  "${CMAKE_CURRENT_SOURCE_DIR}/.."
  "${REPO_ROOT}"
)
if(EXISTS "${TESTBENCH_DARSANA2026_REPO}/ladder_filter.hpp")
  target_include_directories(host_bench PRIVATE "${TESTBENCH_DARSANA2026_REPO}")
  target_compile_definitions(host_bench PRIVATE TARGETS_HAVE_DARSANA2026=1)
else()
  target_compile_definitions(host_bench PRIVATE TARGETS_HAVE_DARSANA2026=0)
endif()
target_link_libraries(host_bench PRIVATE daisy_model teensy_model)
target_compile_features(host_bench PRIVATE cxx_std_20)
