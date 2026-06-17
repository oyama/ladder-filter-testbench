#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include "case_linear_cutoff_accuracy.hpp"

namespace linear_resonance_gain {

using Config = linear_cutoff_accuracy::Config;

template <LadderFilterModel FilterT>
inline void write_csv(const std::filesystem::path& path, const Config& config) {
    linear_cutoff_accuracy::write_csv<FilterT>(path, config);
}

struct Case {
    using Config = linear_resonance_gain::Config;

    static void apply_overrides(Config& config, const CliOverrides& overrides) {
        linear_cutoff_accuracy::Case::apply_overrides(config, overrides);
    }

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        linear_resonance_gain::write_csv<FilterT>(path, config);
    }
};

}  // namespace linear_resonance_gain
