#pragma once

#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

#include "tests/linear_response_shape.hpp"

inline std::vector<std::string_view> case_names() {
    return {"linear_response_shape"};
}

template <typename Fn>
void dispatch_case(std::string_view case_name, Fn&& fn) {
    if (case_name == "linear_response_shape") {
        fn.template operator()<linear_response_shape::Case>("linear_response_shape");
        return;
    }
    throw std::runtime_error("Unknown case: " + std::string(case_name));
}
