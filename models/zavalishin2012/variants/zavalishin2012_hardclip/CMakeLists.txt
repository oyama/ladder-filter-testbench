# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
add_library(zavalishin2012_hardclip INTERFACE)
target_include_directories(zavalishin2012_hardclip INTERFACE ${CMAKE_CURRENT_SOURCE_DIR})
target_compile_features(zavalishin2012_hardclip INTERFACE cxx_std_20)
