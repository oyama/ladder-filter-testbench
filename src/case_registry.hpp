#pragma once

#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

#include "tests/case_linear_frequency_response.hpp"
#include "tests/case_linear_resonance_gain.hpp"
#include "tests/case_linear_cutoff_accuracy.hpp"
#include "tests/case_self_oscillation_sustain.hpp"
#include "tests/case_nonlinear_cutoff_shift.hpp"
#include "tests/case_nonlinear_cutoff_sweep.hpp"
#include "tests/case_nonlinear_harmonic_spectra.hpp"
#include "tests/case_nonlinear_harmonic_evolution.hpp"

inline std::vector<std::string_view> case_names() {
    return {"linear_frequency_response", "linear_cutoff_accuracy",
            "linear_resonance_gain",
            "self_oscillation_sustain",
            "nonlinear_cutoff_shift", "nonlinear_cutoff_sweep",
            "nonlinear_harmonic_spectra",
            "nonlinear_harmonic_evolution"};
}

template <typename Fn>
void dispatch_case(std::string_view case_name, Fn&& fn) {
    if (case_name == "linear_frequency_response") {
        fn.template operator()<linear_frequency_response::Case>("linear_frequency_response");
        return;
    }
    if (case_name == "linear_cutoff_accuracy") {
        fn.template operator()<linear_cutoff_accuracy::Case>("linear_cutoff_accuracy");
        return;
    }
    if (case_name == "linear_resonance_gain") {
        fn.template operator()<linear_resonance_gain::Case>("linear_resonance_gain");
        return;
    }
    if (case_name == "self_oscillation_sustain") {
        fn.template operator()<self_oscillation_sustain::Case>("self_oscillation_sustain");
        return;
    }
    if (case_name == "nonlinear_cutoff_shift") {
        fn.template operator()<nonlinear_cutoff_shift::Case>("nonlinear_cutoff_shift");
        return;
    }
    if (case_name == "nonlinear_cutoff_sweep") {
        fn.template operator()<nonlinear_cutoff_sweep::Case>("nonlinear_cutoff_sweep");
        return;
    }
    if (case_name == "nonlinear_harmonic_spectra") {
        fn.template operator()<nonlinear_harmonic_spectra::Case>("nonlinear_harmonic_spectra");
        return;
    }
    if (case_name == "nonlinear_harmonic_evolution") {
        fn.template operator()<nonlinear_harmonic_evolution::Case>("nonlinear_harmonic_evolution");
        return;
    }
    throw std::runtime_error("Unknown case: " + std::string(case_name));
}
