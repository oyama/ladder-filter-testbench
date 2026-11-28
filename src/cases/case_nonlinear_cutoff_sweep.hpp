#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <stdexcept>

#include "../model_api.hpp"
#include "cli_overrides.hpp"
#include "csv_utils.hpp"

namespace nonlinear_cutoff_sweep {

struct Config {
    float sampling_rate = 96000.0f;
    float cutoff_start_hz = 20.0f;
    float cutoff_end_hz = 15000.0f;
    float resonance_k = 3.5f;
    float input_amp = 0.1f;
    float input_freq = 130.81278265f;  // C3
    float duration = 4.0f;
};

inline float cutoff_at_time(const Config& config, float time_s) {
    const float ratio = config.cutoff_end_hz / config.cutoff_start_hz;
    const float phase = std::clamp(time_s / config.duration, 0.0f, 1.0f);
    return config.cutoff_start_hz * std::exp(std::log(ratio) * phase);
}

template <LadderFilterModel FilterT>
inline void write_csv(const std::filesystem::path& path, const Config& config) {
    std::filesystem::create_directories(path.parent_path());

    std::ofstream ofs(path);
    if (!ofs) {
        throw std::runtime_error("Failed to open output CSV: " + path.string());
    }

    ofs << "cutoff_hz,resonance_k,freq_hz,input_amp,sampling_rate,num_samples,time_s,output_v\n";
    ofs << std::setprecision(9);

    const std::size_t num_samples =
        static_cast<std::size_t>(std::lround(config.duration * config.sampling_rate));
    const float dt = 1.0f / config.sampling_rate;

    FilterT filter(config.sampling_rate);
    filter.clear();
    filter.set_cutoff(config.cutoff_start_hz);  // pre-warm to sweep start
    filter.set_resonance(config.resonance_k);

    for (std::size_t n = 0; n < num_samples; ++n) {
        const float time_s = static_cast<float>(n) * dt;
        const float cutoff_hz = cutoff_at_time(config, time_s);
        const float phase = std::fmod(config.input_freq * time_s, 1.0f);
        const float saw = config.input_amp * (2.0f * phase - 1.0f);

        filter.set_cutoff(cutoff_hz);
        const float out = filter.process(saw);

        ofs << cutoff_hz << ',' << config.resonance_k << ',' << config.input_freq << ','
            << config.input_amp << ',' << config.sampling_rate << ',' << num_samples << ','
            << time_s << ',' << out << '\n';
    }
    finish_csv(ofs, path);
}

struct Case {
    using Config = nonlinear_cutoff_sweep::Config;

    static void apply_overrides(Config& config, const CliOverrides& overrides) {
        if (overrides.sampling_rate > 0.0f) config.sampling_rate = overrides.sampling_rate;
        if (overrides.cutoff_start > 0.0f) config.cutoff_start_hz = overrides.cutoff_start;
        if (overrides.cutoff_end > 0.0f) config.cutoff_end_hz = overrides.cutoff_end;
        if (overrides.resonance_k.has_value()) config.resonance_k = *overrides.resonance_k;
        if (overrides.input_amp.has_value()) config.input_amp = *overrides.input_amp;
        if (overrides.input_freq > 0.0f) config.input_freq = overrides.input_freq;
        if (overrides.duration > 0.0f) config.duration = overrides.duration;
    }

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        nonlinear_cutoff_sweep::write_csv<FilterT>(path, config);
    }
};

}  // namespace nonlinear_cutoff_sweep
