# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
add_library(huovilainen2004 INTERFACE)
target_include_directories(huovilainen2004 INTERFACE ${CMAKE_CURRENT_SOURCE_DIR})
target_compile_features(huovilainen2004 INTERFACE cxx_std_20)
