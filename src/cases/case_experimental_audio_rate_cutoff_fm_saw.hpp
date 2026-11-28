#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <stdexcept>

#include "../model_api.hpp"
#include "cli_overrides.hpp"
#include "csv_utils.hpp"

namespace audio_rate_cutoff_fm_saw {

constexpr float kPi = 3.14159265358979323846f;

struct Config {
    float sampling_rate = 96000.0f;
    float cutoff_min_hz = 300.0f;
    float cutoff_max_hz = 2400.0f;
    float resonance_k = 3.0f;
    float input_amp = 0.5f;
    float input_freq = 220.0f;
    float cutoff_mod_freq_hz = 160.0f;
    float settle_time_s = 0.05f;
    float record_time_s = 0.5f;
};

inline float cutoff_at_time(const Config& config, float time_s) {
    const float center_hz = std::sqrt(config.cutoff_min_hz * config.cutoff_max_hz);
    const float depth_oct = std::log2(config.cutoff_max_hz / center_hz);
    return center_hz *
           std::exp(std::log(2.0f) * depth_oct *
                    std::sin(2.0f * kPi * config.cutoff_mod_freq_hz * time_s));
}

inline float input_at_time(const Config& config, float time_s) {
    const float phase = std::fmod(config.input_freq * time_s, 1.0f);
    const float wrapped = phase - std::floor(phase + 0.5f);
    return config.input_amp * (2.0f * wrapped);
}

template <LadderFilterModel FilterT>
inline void write_csv(const std::filesystem::path& path, const Config& config) {
    std::filesystem::create_directories(path.parent_path());

    std::ofstream ofs(path);
    if (!ofs) throw std::runtime_error("Failed to open output CSV: " + path.string());

    ofs << "cutoff_hz,resonance_k,freq_hz,input_amp,cutoff_mod_freq_hz,sampling_rate,time_s,input_v,output_v\n";
    ofs << std::setprecision(9);

    const std::size_t settle_samples =
        static_cast<std::size_t>(std::lround(config.settle_time_s * config.sampling_rate));
    const std::size_t record_samples =
        static_cast<std::size_t>(std::lround(config.record_time_s * config.sampling_rate));
    const std::size_t total_samples = settle_samples + record_samples;
    const float dt = 1.0f / config.sampling_rate;

    FilterT filter(config.sampling_rate);
    filter.clear();
    filter.set_resonance(config.resonance_k);
    filter.set_cutoff(cutoff_at_time(config, 0.0f));

    for (std::size_t n = 0; n < total_samples; ++n) {
        const float abs_time_s = static_cast<float>(n) * dt;
        const float cutoff_hz = cutoff_at_time(config, abs_time_s);
        const float input_v = input_at_time(config, abs_time_s);
        filter.set_cutoff(cutoff_hz);
        const float output_v = filter.process(input_v);
        if (n < settle_samples) continue;
        const float time_s = static_cast<float>(n - settle_samples) * dt;
        ofs << cutoff_hz << ',' << config.resonance_k << ',' << config.input_freq << ','
            << config.input_amp << ',' << config.cutoff_mod_freq_hz << ',' << config.sampling_rate
            << ',' << time_s << ',' << input_v << ',' << output_v << '\n';
    }
    finish_csv(ofs, path);
}

struct Case {
    using Config = audio_rate_cutoff_fm_saw::Config;

    static void apply_overrides(Config& config, const CliOverrides& overrides) {
        if (overrides.sampling_rate > 0.0f) config.sampling_rate = overrides.sampling_rate;
        if (overrides.cutoff_start > 0.0f) config.cutoff_min_hz = overrides.cutoff_start;
        if (overrides.cutoff_end > 0.0f) config.cutoff_max_hz = overrides.cutoff_end;
        if (overrides.resonance_k.has_value()) config.resonance_k = *overrides.resonance_k;
        if (overrides.input_amp.has_value()) config.input_amp = *overrides.input_amp;
        if (overrides.input_freq > 0.0f) config.input_freq = overrides.input_freq;
        if (overrides.duration > 0.0f) config.record_time_s = overrides.duration;
        if (overrides.cutoff_mod_freq > 0.0f) config.cutoff_mod_freq_hz = overrides.cutoff_mod_freq;
    }

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        audio_rate_cutoff_fm_saw::write_csv<FilterT>(path, config);
    }
};

}  // namespace audio_rate_cutoff_fm_saw
