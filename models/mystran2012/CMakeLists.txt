# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
add_library(mystran2012 INTERFACE)
target_include_directories(mystran2012 INTERFACE ${CMAKE_CURRENT_SOURCE_DIR})
target_compile_features(mystran2012 INTERFACE cxx_std_20)
