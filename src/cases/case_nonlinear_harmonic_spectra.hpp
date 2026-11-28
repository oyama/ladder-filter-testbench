#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <algorithm>
#include <cmath>
#include <numbers>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <stdexcept>
#include <string>
#include <vector>

#include "../model_api.hpp"
#include "cli_overrides.hpp"

namespace nonlinear_harmonic_spectra {

struct Config {
    float sampling_rate = 48000.0f * 8.0f;  // 384 kHz
    float cutoff_hz = 1000.0f;
    float resonance_k = 4.0f;
    float input_amp = 0.1f;
    float duration = 2.0f;
    float f_start = 20.0f;
    float f_end = 100000.0f;
};

template <LadderFilterModel FilterT>
inline void write_csv(const std::filesystem::path& path, const Config& config) {
    std::filesystem::create_directories(path.parent_path());

    std::ofstream ofs(path);
    if (!ofs) {
        throw std::runtime_error("Failed to open output CSV: " + path.string());
    }

    // duration_s / f_start_hz / f_end_hz describe the sweep actually played
    // (f_end after the cap below) so the analysis can rebuild its inverse filter
    // from the CSV instead of assuming the defaults.
    ofs << "cutoff_hz,resonance_k,input_amp,sampling_rate,num_samples,"
           "duration_s,f_start_hz,f_end_hz,time_s,output_v\n";
    ofs << std::setprecision(9);

    const std::size_t num_samples =
        static_cast<std::size_t>(config.sampling_rate * config.duration);
    const float dt = 1.0f / config.sampling_rate;
    const double two_pi = 2.0 * std::numbers::pi;

    // Cap f_end at 0.45 * fs (90 % of Nyquist) to avoid aliasing at any sample
    // rate. At 44.1 kHz (Teensy) this gives ~19.8 kHz; at 384 kHz the cap is
    // 172.8 kHz, above config.f_end (100 kHz), so higher-rate models are unaffected.
    const float f_end = std::min(config.f_end, config.sampling_rate * 0.45f);
    if (!(f_end > config.f_start)) {
        // L below would be infinite or negative and every sample NaN.
        throw std::runtime_error("sweep end frequency (" + std::to_string(f_end) +
                                 " Hz after the 0.45*fs cap) must be above --f-start (" +
                                 std::to_string(config.f_start) + " Hz)");
    }

    // Farina (2000): L = T / ln(f_end / f_start)
    const double L = static_cast<double>(config.duration) /
                     std::log(static_cast<double>(f_end) / static_cast<double>(config.f_start));

    FilterT filter(config.sampling_rate);
    filter.clear();
    filter.set_cutoff(config.cutoff_hz);
    filter.set_resonance(config.resonance_k);

    for (std::size_t n = 0; n < num_samples; ++n) {
        const double t = static_cast<double>(n) * dt;
        // phi(t) = 2*pi * f_start * L * (exp(t/L) - 1)
        const double phi = two_pi * config.f_start * L * (std::exp(t / L) - 1.0);
        const float input_v = config.input_amp * static_cast<float>(std::sin(phi));
        const float output_v = filter.process(input_v);

        ofs << config.cutoff_hz << ',' << config.resonance_k << ',' << config.input_amp << ','
            << config.sampling_rate << ',' << num_samples << ',' << config.duration << ','
            << config.f_start << ',' << f_end << ',' << t << ',' << output_v << '\n';
    }
}

struct Case {
    using Config = nonlinear_harmonic_spectra::Config;

    static void apply_overrides(Config& config, const CliOverrides& overrides) {
        if (overrides.sampling_rate > 0.0f) config.sampling_rate = overrides.sampling_rate;
        if (overrides.cutoff > 0.0f) config.cutoff_hz = overrides.cutoff;
        if (overrides.resonance_k.has_value()) config.resonance_k = *overrides.resonance_k;
        if (overrides.input_amp.has_value()) config.input_amp = *overrides.input_amp;
        if (overrides.duration > 0.0f) config.duration = overrides.duration;
        if (overrides.f_start > 0.0f) config.f_start = overrides.f_start;
        if (overrides.f_end > 0.0f) config.f_end = overrides.f_end;
    }

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        nonlinear_harmonic_spectra::write_csv<FilterT>(path, config);
    }
};

}  // namespace nonlinear_harmonic_spectra
