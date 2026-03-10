#pragma once

#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

#include "tests/linear_response_shape.hpp"
#include "tests/resonance_peak_accuracy.hpp"
#include "tests/self_oscillation.hpp"
#include "tests/nonlinear_fc_shift.hpp"
#include "tests/nonlinear_harmonics.hpp"
#include "tests/harmonic_vs_level.hpp"

inline std::vector<std::string_view> case_names() {
    return {"linear_response_shape", "resonance_peak_accuracy",
            "self_oscillation", "nonlinear_fc_shift", "nonlinear_harmonics",
            "harmonic_vs_level"};
}

template <typename Fn>
void dispatch_case(std::string_view case_name, Fn&& fn) {
    if (case_name == "linear_response_shape") {
        fn.template operator()<linear_response_shape::Case>("linear_response_shape");
        return;
    }
    if (case_name == "resonance_peak_accuracy") {
        fn.template operator()<resonance_peak_accuracy::Case>("resonance_peak_accuracy");
        return;
    }
    if (case_name == "self_oscillation") {
        fn.template operator()<self_oscillation::Case>("self_oscillation");
        return;
    }
    if (case_name == "nonlinear_fc_shift") {
        fn.template operator()<nonlinear_fc_shift::Case>("nonlinear_fc_shift");
        return;
    }
    if (case_name == "nonlinear_harmonics") {
        fn.template operator()<nonlinear_harmonics::Case>("nonlinear_harmonics");
        return;
    }
    if (case_name == "harmonic_vs_level") {
        fn.template operator()<harmonic_vs_level::Case>("harmonic_vs_level");
        return;
    }
    throw std::runtime_error("Unknown case: " + std::string(case_name));
}
