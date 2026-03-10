#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
//
// linear_frequency_response: frequency response via Exponential Sine Sweep (ESS).
//
// Motivation:
//   Impulse-response measurement suffers severe int16 quantisation noise for
//   models with int16 audio transport (e.g. teensy_audio) at low cutoff
//   frequencies: at fc = 27.5 Hz / fs = 44100 Hz the impulse response peak is
//   only ~2 int16 LSBs. ESS distributes energy over time, keeping per-sample
//   amplitude high at every frequency and yielding adequate SNR even at 27 Hz.
//
// Signal:
//   x[n] = A · sin(2π · f1 · L · (exp(n/(fs·L)) − 1))
//   where L = T / ln(f2/f1)   (Farina 2000, exponential chirp)
//
// Deconvolution:
//   Performed in the Python plot tool via frequency-domain regularised division
//   H(f) = Y(f)·conj(X(f)) / (|X(f)|² + ε).
//
// CSV format:
//   Same columns as other test cases (time_s, input_v, output_v, …) so the
//   existing infrastructure (register_test_case, --output, etc.) works as-is.

#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <stdexcept>
#include <vector>

#include "../model_api.hpp"

namespace linear_frequency_response {

struct Config {
    float sampling_rate       = 48000.0f * 8.0f;  // 384 kHz; Teensy overrides to 44100
    float f_low               = 10.0f;      // sweep start frequency (Hz)
    float f_high              = 20000.0f;   // sweep end frequency (Hz)
    float duration_s          = 1.0f;       // sweep length (seconds)
    float input_amp           = 0.01f;      // amplitude (V)
    float cutoff_start_hz     = 27.5f;
    int   cutoff_octave_count = 9;
    float resonance_k         = 2.0f;
};

inline std::vector<float> make_ess_input(float f_low, float f_high,
                                         float duration_s, float fs,
                                         float amp, int num_samples) {
    // Farina (2000) exponential sine sweep.
    const float L = duration_s / std::log(f_high / f_low);
    std::vector<float> x(static_cast<std::size_t>(num_samples));
    for (int n = 0; n < num_samples; ++n) {
        const float t     = static_cast<float>(n) / fs;
        const float phase = 2.0f * static_cast<float>(M_PI)
                            * f_low * L * (std::exp(t / L) - 1.0f);
        x[static_cast<std::size_t>(n)] = amp * std::sin(phase);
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

    const int   num_samples = static_cast<int>(
        std::lround(config.sampling_rate * config.duration_s));
    const float dt = 1.0f / config.sampling_rate;

    for (int octave = 0; octave < config.cutoff_octave_count; ++octave) {
        const float cutoff_hz =
            config.cutoff_start_hz * std::pow(2.0f, static_cast<float>(octave));

        FilterT filter(config.sampling_rate);
        filter.clear();
        filter.set_cutoff(cutoff_hz);
        filter.set_resonance(config.resonance_k);

        const std::vector<float> input_v = make_ess_input(
            config.f_low, config.f_high, config.duration_s,
            config.sampling_rate, config.input_amp, num_samples);

        for (int n = 0; n < num_samples; ++n) {
            const float out_v = filter.process(
                input_v[static_cast<std::size_t>(n)]);

            ofs << cutoff_hz              << ','
                << config.resonance_k    << ','
                << config.input_amp      << ','
                << config.sampling_rate  << ','
                << num_samples           << ','
                << static_cast<float>(n) * dt << ','
                << input_v[static_cast<std::size_t>(n)] << ','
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
