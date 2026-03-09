#pragma once

#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

#include "tests/linear_response_shape.hpp"
#include "tests/resonance_peak_accuracy.hpp"

inline std::vector<std::string_view> case_names() {
    return {"linear_response_shape", "resonance_peak_accuracy"};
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
    throw std::runtime_error("Unknown case: " + std::string(case_name));
}
