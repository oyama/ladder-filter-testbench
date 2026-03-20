#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
//
// linear_frequency_response: small-signal frequency response via impulse FFT.
//
// Motivation:
//   For strongly nonlinear variants, ESS deconvolution at nominal drive can
//   leak nonlinear products into the "linear" estimate. A small impulse keeps
//   the test aligned with the intended small-signal transfer-function view.
//
// Signal:
//   Single-sample impulse of amplitude A.
//
// CSV format:
//   Same columns as other test cases (time_s, input_v, output_v, …) so the
//   existing infrastructure (register_test_case, --output, etc.) works as-is.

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
    float sampling_rate = 48000.0f;   // 48 kHz — matches D'Angelo (2014)
    int   num_samples   = 262144;     // 2^18 for FFT convenience
    float input_amp     = 0.01f;      // impulse amplitude (V)
    float resonance_k   = 2.0f;
    // 88-key grand piano range: A0..A8 in 1-octave steps
    std::vector<float> cutoff_hz_list = {
        27.5f, 55.0f, 110.0f, 220.0f, 440.0f, 880.0f, 1760.0f, 3520.0f,
        7040.0f
    };
};

inline std::vector<float> make_impulse_input(float amp, std::size_t num_samples) {
    std::vector<float> x(num_samples, 0.0f);
    if (!x.empty()) {
        x[0] = amp;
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
    if (!ofs)
        throw std::runtime_error("Failed to open output CSV: " + path.string());

    write_csv_header(ofs);
    ofs << std::setprecision(9);

    const std::size_t num_samples = static_cast<std::size_t>(config.num_samples);
    const float dt = 1.0f / config.sampling_rate;

    for (float cutoff_hz : config.cutoff_hz_list) {

        FilterT filter(config.sampling_rate);
        filter.clear();
        filter.set_cutoff(cutoff_hz);
        filter.set_resonance(config.resonance_k);

        const std::vector<float> input_v =
            make_impulse_input(config.input_amp, num_samples);

        for (std::size_t n = 0; n < num_samples; ++n) {
            const float out_v = filter.process(input_v[n]);

            ofs << cutoff_hz              << ','
                << config.resonance_k    << ','
                << config.input_amp      << ','
                << config.sampling_rate  << ','
                << num_samples           << ','
                << static_cast<float>(n) * dt << ','
                << input_v[n] << ','
                << out_v                 << '\n';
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
