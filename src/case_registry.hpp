#pragma once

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

inline std::vector<std::string_view> case_names() {
    return {
#define TESTBENCH_CASE(name, case_namespace, ...) #name,
#include "case_definitions.inc"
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
#include "case_definitions.inc"
#undef TESTBENCH_CASE
    throw std::runtime_error("Unknown case: " + std::string(case_name));
}
