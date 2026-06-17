# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
cmake_minimum_required(VERSION 3.22)
project(ladder_filter_testbench LANGUAGES C CXX)

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
list(APPEND CMAKE_MODULE_PATH "${CMAKE_SOURCE_DIR}/cmake")

include(cmake/testbench_register_model.cmake)

# Canonical models (always registered).
testbench_register_model(huovilainen2004)
testbench_register_model(zavalishin2012)
testbench_register_model(dangelo2014)
testbench_register_model(dangelo2013)
testbench_register_model(faust)
testbench_register_model(teensy)
testbench_register_model(daisy)
testbench_register_model(mystran2012)
testbench_register_model(puredata)

# Implementation and ablation variants (precision, LUT, saturator
# substitutions, boundary placement, stage ablation) are research /
# paper-reproduction models, kept out of the default `testbench --list`.
# Enable with `cmake -DTESTBENCH_VARIANTS=ON` (see REPRODUCING.md).
option(TESTBENCH_VARIANTS "Register implementation and ablation model variants" OFF)
if(TESTBENCH_VARIANTS)
    include(cmake/model_variants.cmake)
endif()

# Generate src/model_registry.hpp in the build tree.
generate_model_registry()

add_executable(testbench src/cases/main.cpp)
target_include_directories(testbench PRIVATE
  "${MODEL_REGISTRY_INCLUDE_DIR}"
  "${CMAKE_SOURCE_DIR}/src"
  "${CMAKE_SOURCE_DIR}"
)
target_link_libraries(testbench PRIVATE ${TESTBENCH_MODULE_TARGETS})
target_compile_features(testbench PRIVATE cxx_std_20)
testbench_apply_runtime_paths(testbench)
