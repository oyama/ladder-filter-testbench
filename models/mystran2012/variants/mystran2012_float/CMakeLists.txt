# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
add_library(mystran2012_float INTERFACE)
target_include_directories(mystran2012_float INTERFACE ${CMAKE_CURRENT_SOURCE_DIR})
target_compile_features(mystran2012_float INTERFACE cxx_std_20)
