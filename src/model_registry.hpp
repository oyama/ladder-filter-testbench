#pragma once

#include <stdexcept>
#include <string>
#include <string_view>

#include "models/dangelo2014/ladder_filter.hpp"
#include "models/juce/ladder_filter.hpp"

template <typename Fn>
void dispatch_model(std::string_view model_name, Fn&& fn) {
    if (model_name == "dangelo2014") {
        fn.template operator()<dangelo2014::LadderFilter>("dangelo2014");
        return;
    }
    if (model_name == "juce") {
        fn.template operator()<juce_model::LadderFilter>("juce");
        return;
    }

    throw std::runtime_error("Unknown model: " + std::string(model_name));
}
