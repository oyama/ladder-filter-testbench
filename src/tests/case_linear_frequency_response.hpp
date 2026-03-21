#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
//
// linear_frequency_response: frequency response via Exponential Sine Sweep (ESS).

#include <cmath>
#include <filesystem>
#include <numbers>
#include <fstream>
#include <iomanip>
#include <stdexcept>
#include <vector>

#include "../model_api.hpp"

namespace linear_frequency_response {

struct Config {
    float sampling_rate = 48000.0f;
    float f_low = 10.0f;
    float f_high = 20000.0f;
    float duration_s = 1.0f;
    float input_amp = 0.01f;
    float resonance_k = 2.0f;
    std::vector<float> cutoff_hz_list = {
        27.5f, 55.0f, 110.0f, 220.0f, 440.0f, 880.0f, 1760.0f, 3520.0f, 7040.0f
    };
};

inline std::vector<float> make_ess_input(float f_low, float f_high,
                                         float duration_s, float fs,
                                         float amp, std::size_t num_samples) {
    const float L = duration_s / std::log(f_high / f_low);
    std::vector<float> x(num_samples);
    for (std::size_t n = 0; n < num_samples; ++n) {
        const float t = static_cast<float>(n) / fs;
        const float phase = 2.0f * std::numbers::pi_v<float>
                            * f_low * L * (std::exp(t / L) - 1.0f);
        x[n] = amp * std::sin(phase);
    }
    return x;
}

inline void write_csv_header(std::ofstream& ofs) {
    ofs << "cutoff_hz,resonance_k,input_amp,sampling_rate,num_samples,"
           "time_s,input_v,output_v\n";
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

    const std::size_t num_samples = static_cast<std::size_t>(
        std::lround(config.sampling_rate * config.duration_s));
    const float dt = 1.0f / config.sampling_rate;

    for (float cutoff_hz : config.cutoff_hz_list) {
        FilterT filter(config.sampling_rate);
        filter.clear();
        filter.set_cutoff(cutoff_hz);
        filter.set_resonance(config.resonance_k);

        const std::vector<float> input_v = make_ess_input(
            config.f_low, config.f_high, config.duration_s,
            config.sampling_rate, config.input_amp, num_samples);

        for (std::size_t n = 0; n < num_samples; ++n) {
            const float out_v = filter.process(input_v[n]);

            ofs << cutoff_hz << ','
                << config.resonance_k << ','
                << config.input_amp << ','
                << config.sampling_rate << ','
                << num_samples << ','
                << static_cast<float>(n) * dt << ','
                << input_v[n] << ','
                << out_v << '\n';
        }
    }
}

struct Case {
    using Config = linear_frequency_response::Config;

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path,
                          const Config& config) {
        linear_frequency_response::write_csv<FilterT>(path, config);
    }
};

}  // namespace linear_frequency_response
