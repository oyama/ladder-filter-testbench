#pragma once

#include "case_linear_resonance_peak.hpp"

namespace linear_resonance_gain {

using Config = linear_resonance_peak::Config;

template <LadderFilterModel FilterT>
inline void write_csv(const std::filesystem::path& path, const Config& config) {
    linear_resonance_peak::write_csv<FilterT>(path, config);
}

struct Case {
    using Config = linear_resonance_gain::Config;

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path,
                          const Config& config) {
        linear_resonance_gain::write_csv<FilterT>(path, config);
    }
};

}  // namespace linear_resonance_gain
