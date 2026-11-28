#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

#include "cases/case_linear_frequency_response.hpp"
#include "cases/case_linear_resonance_gain.hpp"
#include "cases/case_linear_cutoff_accuracy.hpp"
#include "cases/case_self_oscillation_sustain.hpp"
#include "cases/case_nonlinear_cutoff_shift.hpp"
#include "cases/case_nonlinear_cutoff_sweep.hpp"
#include "cases/case_nonlinear_harmonic_spectra.hpp"
#include "cases/case_nonlinear_drive_sweep.hpp"
#include "cases/case_experimental_audio_rate_cutoff_fm.hpp"
#include "cases/case_experimental_audio_rate_cutoff_fm_saw.hpp"
#include "cases/case_experimental_audio_rate_cutoff_fm_pulse.hpp"

// Stable cases only: experimental cases stay dispatchable but are not listed.
inline std::vector<std::string_view> case_names() {
    return {
#define TESTBENCH_CASE(name, ...) #name,
#define TESTBENCH_EXPERIMENTAL_CASE(...)
#include "case_definitions.inc"
#undef TESTBENCH_EXPERIMENTAL_CASE
#undef TESTBENCH_CASE
    };
}

template <typename Fn>
void dispatch_case(std::string_view case_name, Fn&& fn) {
#define TESTBENCH_CASE(name, case_namespace, ...)            \
    if (case_name == #name) {                                \
        fn.template operator()<case_namespace::Case>(#name); \
        return;                                              \
    }
#define TESTBENCH_EXPERIMENTAL_CASE(...) TESTBENCH_CASE(__VA_ARGS__)
#include "case_definitions.inc"
#undef TESTBENCH_EXPERIMENTAL_CASE
#undef TESTBENCH_CASE
    throw std::runtime_error("Unknown case: " + std::string(case_name));
}
