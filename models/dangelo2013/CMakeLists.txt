# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
add_library(dangelo2013 INTERFACE)
target_include_directories(dangelo2013 INTERFACE ${CMAKE_CURRENT_SOURCE_DIR})
target_compile_features(dangelo2013 INTERFACE cxx_std_20)
