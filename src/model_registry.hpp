#pragma once

#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

#include "models/huovilainen2004/ladder_filter.hpp"
#include "models/mystran2012/ladder_filter.hpp"
#include "models/mystran2012_sat_scaled/ladder_filter.hpp"
#include "models/dangelo2014/ladder_filter.hpp"
#include "models/juce/ladder_filter.hpp"
#include "models/juce_io_scaled/ladder_filter.hpp"
#include "models/teensy/ladder_filter.hpp"
#include "models/teensy_io_scaled/ladder_filter.hpp"
#include "models/daisy/ladder_filter.hpp"
#include "models/daisy_io_scaled/ladder_filter.hpp"
#include "models/zavalishin2012/ladder_filter.hpp"
#include "models/faust/ladder_filter.hpp"

inline std::vector<std::string_view> model_names() {
    return {"huovilainen2004", "zavalishin2012", "dangelo2014", "faust", "juce", "teensy", "daisy", "mystran2012", "juce_io_scaled", "teensy_io_scaled", "daisy_io_scaled", "mystran2012_sat_scaled"};
}

template <typename Fn>
void dispatch_model(std::string_view model_name, Fn&& fn) {
    if (model_name == "huovilainen2004") {
        fn.template operator()<huovilainen2004::LadderFilter>("huovilainen2004");
        return;
    }
    if (model_name == "dangelo2014") {
        fn.template operator()<dangelo2014::LadderFilter>("dangelo2014");
        return;
    }
    if (model_name == "juce") {
        fn.template operator()<juce_model::LadderFilter>("juce");
        return;
    }
    if (model_name == "juce_io_scaled") {
        fn.template operator()<juce_io_scaled::LadderFilter>("juce_io_scaled");
        return;
    }
    if (model_name == "teensy") {
        fn.template operator()<teensy_audio::LadderFilter>("teensy");
        return;
    }
    if (model_name == "teensy_io_scaled") {
        fn.template operator()<teensy_io_scaled::LadderFilter>("teensy_io_scaled");
        return;
    }
    if (model_name == "daisy") {
        fn.template operator()<daisy::LadderFilter>("daisy");
        return;
    }
    if (model_name == "daisy_io_scaled") {
        fn.template operator()<daisy_io_scaled::LadderFilter>("daisy_io_scaled");
        return;
    }
    if (model_name == "mystran2012") {
        fn.template operator()<mystran2012::LadderFilter>("mystran2012");
        return;
    }
    if (model_name == "mystran2012_sat_scaled") {
        fn.template operator()<mystran2012_sat_scaled::LadderFilter>("mystran2012_sat_scaled");
        return;
    }
    if (model_name == "zavalishin2012") {
        fn.template operator()<zavalishin2012::LadderFilter>("zavalishin2012");
        return;
    }
    if (model_name == "faust") {
        fn.template operator()<faust::LadderFilter>("faust");
        return;
    }
    throw std::runtime_error("Unknown model: " + std::string(model_name));
}
