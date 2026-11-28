#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <cmath>
#include <numbers>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <stdexcept>

#include "../model_api.hpp"
#include "cli_overrides.hpp"
#include "csv_utils.hpp"

namespace self_oscillation_sustain {

struct Config {
    float sampling_rate = 96000.0f;
    float cutoff_hz = 1000.0f;
    float resonance_k = 4.3f;
    float input_amp = 1.0f;
    float input_freq_hz = 1570.8f;
    float input_duration_s = 1.0f;
    float observe_duration_s = 1.0f;
};

inline void write_csv_header(std::ofstream& ofs) {
    ofs << "cutoff_hz,resonance_k,input_amp,sampling_rate,num_samples,time_s,input_v,output_v\n";
}

template <LadderFilterModel FilterT>
inline void write_csv(const std::filesystem::path& path, const Config& config) {
    std::filesystem::create_directories(path.parent_path());

    std::ofstream ofs(path);
    if (!ofs) {
        throw std::runtime_error("Failed to open output CSV: " + path.string());
    }

    write_csv_header(ofs);
    ofs << std::setprecision(9);

    const float total_duration = config.input_duration_s + config.observe_duration_s;
    const std::size_t num_samples =
        static_cast<std::size_t>(std::lround(total_duration * config.sampling_rate));
    const float dt = 1.0f / config.sampling_rate;
    const float two_pi = 2.0f * std::numbers::pi_v<float>;

    FilterT filter(config.sampling_rate);
    filter.clear();
    filter.set_cutoff(config.cutoff_hz);
    filter.set_resonance(config.resonance_k);

    for (std::size_t n = 0; n < num_samples; ++n) {
        const float t = static_cast<float>(n) * dt;
        const float envelope = (t < config.input_duration_s) ? 1.0f : 0.0f;
        const float input_v =
            config.input_amp * std::sin(two_pi * config.input_freq_hz * t) * envelope;
        const float output_v = filter.process(input_v);

        ofs << config.cutoff_hz << ',' << config.resonance_k << ',' << config.input_amp << ','
            << config.sampling_rate << ',' << num_samples << ',' << t << ',' << input_v << ','
            << output_v << '\n';
    }
    finish_csv(ofs, path);
}

struct Case {
    using Config = self_oscillation_sustain::Config;

    static void apply_overrides(Config& config, const CliOverrides& overrides) {
        if (overrides.sampling_rate > 0.0f) config.sampling_rate = overrides.sampling_rate;
        if (overrides.cutoff > 0.0f) config.cutoff_hz = overrides.cutoff;
        if (overrides.resonance_k.has_value()) config.resonance_k = *overrides.resonance_k;
        if (overrides.input_amp.has_value()) config.input_amp = *overrides.input_amp;
        if (overrides.input_freq > 0.0f) config.input_freq_hz = overrides.input_freq;
    }

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        self_oscillation_sustain::write_csv<FilterT>(path, config);
    }
};

}  // namespace self_oscillation_sustain
