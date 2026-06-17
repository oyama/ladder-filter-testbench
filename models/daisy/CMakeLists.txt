# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
# daisy_model — DaisySP LadderFilter wrapper
#
# Compiles ladder.cpp from the DaisySP submodule (models/daisy/lib/DaisySP) as a static
# library and exposes the testbench wrapper header (ladder_filter.hpp).
#
# Include paths:
#   PUBLIC  models/daisy/           — wrapper header (ladder_filter.hpp)
#   PUBLIC  DaisySP/Source/Filters/ — daisysp::LadderFilter (ladder.h)
#   PRIVATE DaisySP/Source/         — Utility/dsp.h needed by ladder.cpp

testbench_set_model_namespace(daisy_model)

add_library(daisy_model STATIC
    ${CMAKE_CURRENT_SOURCE_DIR}/lib/DaisySP/Source/Filters/ladder.cpp
)

target_include_directories(daisy_model
    PUBLIC  ${CMAKE_CURRENT_SOURCE_DIR}
    PUBLIC  ${CMAKE_CURRENT_SOURCE_DIR}/lib/DaisySP/Source/Filters
    PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/lib/DaisySP/Source
)

target_compile_features(daisy_model PUBLIC cxx_std_20)
target_compile_options(daisy_model PRIVATE -O3 -Ofast -ffast-math -funroll-loops)
