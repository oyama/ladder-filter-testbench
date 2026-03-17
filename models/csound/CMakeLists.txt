# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA

add_library(csound_model INTERFACE)
target_include_directories(csound_model INTERFACE
    ${CMAKE_CURRENT_SOURCE_DIR}
    ${CMAKE_SOURCE_DIR}/lib/Csound/include
    ${CMAKE_BINARY_DIR}/lib/Csound/CsoundLib64.framework/Versions/6.0/Headers
)
set(CSOUND_MOOGLADDER_INPUT_DRIVE "23.4750606" CACHE STRING "Input pre-drive for the Csound moogladder wrapper")
target_compile_definitions(csound_model INTERFACE
    CSOUND_MOOGLADDER_INPUT_DRIVE=${CSOUND_MOOGLADDER_INPUT_DRIVE}
)
target_link_libraries(csound_model INTERFACE Csound::Csound)
target_compile_features(csound_model INTERFACE cxx_std_20)
