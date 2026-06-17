# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
add_library(dangelo2014 INTERFACE)
target_include_directories(dangelo2014 INTERFACE ${CMAKE_CURRENT_SOURCE_DIR})
target_compile_features(dangelo2014 INTERFACE cxx_std_20)
