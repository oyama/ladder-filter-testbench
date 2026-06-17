# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
add_library(zavalishin2012_lut INTERFACE)
target_include_directories(zavalishin2012_lut INTERFACE ${CMAKE_CURRENT_SOURCE_DIR})
target_compile_features(zavalishin2012_lut INTERFACE cxx_std_20)
