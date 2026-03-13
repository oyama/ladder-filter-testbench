#pragma once

#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

#include "models/huovilainen2004/ladder_filter.hpp"
#include "models/mystran2012/ladder_filter.hpp"
#include "models/mystran2012_sat_tuned/ladder_filter.hpp"
#include "models/dangelo2014/ladder_filter.hpp"
#include "models/juce/ladder_filter.hpp"
#include "models/teensy/ladder_filter.hpp"
#include "models/daisy/ladder_filter.hpp"

inline std::vector<std::string_view> model_names() {
    return {"huovilainen2004", "mystran2012", "mystran2012_sat_tuned", "dangelo2014", "juce", "teensy", "daisy"};
}

template <typename Fn>
void dispatch_model(std::string_view model_name, Fn&& fn) {
    if (model_name == "huovilainen2004") {
        fn.template operator()<huovilainen2004::LadderFilter>("huovilainen2004");
        return;
    }
    if (model_name == "mystran2012") {
        fn.template operator()<mystran2012::LadderFilter>("mystran2012");
        return;
    }
    if (model_name == "mystran2012_sat_tuned") {
        fn.template operator()<mystran2012_sat_tuned::LadderFilter>("mystran2012_sat_tuned");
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
    if (model_name == "teensy") {
        fn.template operator()<teensy_audio::LadderFilter>("teensy");
        return;
    }
    if (model_name == "daisy") {
        fn.template operator()<daisy::LadderFilter>("daisy");
        return;
    }

    throw std::runtime_error("Unknown model: " + std::string(model_name));
}
