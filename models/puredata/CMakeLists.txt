# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
testbench_set_model_namespace(puredata_model)

add_library(puredata_model STATIC
    ${CMAKE_CURRENT_SOURCE_DIR}/bob_interface.c
    ${CMAKE_CURRENT_SOURCE_DIR}/stub/pd_stub.c
)

target_include_directories(puredata_model
    PUBLIC  ${CMAKE_CURRENT_SOURCE_DIR}                        # ladder_filter.hpp, bob_interface.h
    PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/lib/pure-data/src      # m_pd.h
)

# t_int must be pointer-sized; m_pd.h's default on 64-bit is 'long long'
# which is correct, but intptr_t makes the intent explicit.
# PD_FLOATTYPE=float keeps t_float as single-precision (bob~ uses 'double'
# internally via its own #define FLOAT double, independent of this).
target_compile_definitions(puredata_model PRIVATE
    PD_LONGINTTYPE=intptr_t
    PD_FLOATTYPE=float
)

# Suppress pointer <-> integer cast warnings that arise from Pd's DSP chain
# mechanism (dsp_add packs pointers and integers into a t_int array).
# These code paths are never executed in this testbench.
target_compile_options(puredata_model PRIVATE
    $<$<COMPILE_LANGUAGE:C>:
        -Wno-int-to-pointer-cast
        -Wno-pointer-to-int-cast
    >
)

target_compile_features(puredata_model PUBLIC cxx_std_20)
