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
#include <vector>

#include "../model_api.hpp"
#include "cli_overrides.hpp"
#include "csv_utils.hpp"

namespace nonlinear_cutoff_shift {

// Amplitude sweep: 0.001–0.104 V (normalized 0.02–2 × 2VT)
inline constexpr std::size_t N_AMPS = 30;

inline std::vector<float> make_amps() {
    const float lo = 0.001f, hi = 0.104f;
    std::vector<float> amps(N_AMPS);
    for (std::size_t i = 0; i < N_AMPS; ++i) {
        amps[i] = lo * std::pow(hi / lo, static_cast<float>(i) / static_cast<float>(N_AMPS - 1));
    }
    return amps;
}

struct Config {
    float sampling_rate = 96000.0f;
    float cutoff_hz = 1000.0f;
    float resonance_k = 2.0f;

    int settle_cycles = 6;
    int record_cycles = 4;
    float min_settle_s = 0.03f;
    float min_record_s = 0.01f;

    std::vector<float> amps = make_amps();
};

// Non-uniform log-spaced frequency grid covering fc*0.2 to fc*1.0.
// Split into two segments so the upper half (near fc) is sampled more densely,
// where the resonance peak sits and shifts under large-signal drive.
// Segment 1: N_FREQS_LOW  points in [fc*0.2, fc*0.5] (sparse, lower half)
// Segment 2: N_FREQS_HIGH points in [fc*0.5, fc*1.0] (dense, upper half)
//   i=0 of segment 2 equals hi1, so it is skipped to avoid a duplicate at fc*0.5.
// Total points: N_FREQS_LOW + (N_FREQS_HIGH - 1) = 19.
inline constexpr int N_FREQS_LOW  = 8;
inline constexpr int N_FREQS_HIGH = 12;

inline std::vector<float> make_freqs(float cutoff_hz) {
    std::vector<float> freqs;
    freqs.reserve(static_cast<std::size_t>(N_FREQS_LOW + N_FREQS_HIGH - 1));

    const float lo1 = std::log10(cutoff_hz * 0.2f);
    const float hi1 = std::log10(cutoff_hz * 0.5f);
    for (int i = 0; i < N_FREQS_LOW; ++i) {
        freqs.push_back(std::pow(10.0f, lo1 + (hi1 - lo1) * static_cast<float>(i) /
                                            static_cast<float>(N_FREQS_LOW - 1)));
    }

    const float lo2 = std::log10(cutoff_hz * 0.5f);
    const float hi2 = std::log10(cutoff_hz * 1.0f);
    for (int i = 1; i < N_FREQS_HIGH; ++i) {
        freqs.push_back(std::pow(10.0f, lo2 + (hi2 - lo2) * static_cast<float>(i) /
                                            static_cast<float>(N_FREQS_HIGH - 1)));
    }

    return freqs;
}

template <LadderFilterModel FilterT>
inline void write_csv(const std::filesystem::path& path, const Config& config) {
    std::filesystem::create_directories(path.parent_path());

    std::ofstream ofs(path);
    if (!ofs) {
        throw std::runtime_error("Failed to open output CSV: " + path.string());
    }

    ofs << "cutoff_hz,resonance_k,freq_hz,input_amp,sampling_rate,time_s,output_v\n";
    ofs << std::setprecision(9);

    const float two_pi = 2.0f * std::numbers::pi_v<float>;
    const std::vector<float> freqs = make_freqs(config.cutoff_hz);

    for (float amp : config.amps) {
        for (float freq_hz : freqs) {
            const float period = 1.0f / freq_hz;
            const std::size_t settle_samples =
                static_cast<std::size_t>(std::max(config.min_settle_s, config.settle_cycles * period) *
                                         config.sampling_rate);
            const std::size_t record_samples =
                static_cast<std::size_t>(std::max(config.min_record_s, config.record_cycles * period) *
                                         config.sampling_rate);

            FilterT filter(config.sampling_rate);
            filter.clear();
            filter.set_cutoff(config.cutoff_hz);
            filter.set_resonance(config.resonance_k);

            // Settling phase — run filter but do not record
            for (std::size_t n = 0; n < settle_samples; ++n) {
                const float t = static_cast<float>(n) / config.sampling_rate;
                filter.process(amp * std::sin(two_pi * freq_hz * t));
            }

            // Record phase — output steady-state samples
            for (std::size_t n = 0; n < record_samples; ++n) {
                const float t = static_cast<float>(settle_samples + n) / config.sampling_rate;
                const float x = amp * std::sin(two_pi * freq_hz * t);
                const float y = filter.process(x);
                const float t_s = static_cast<float>(n) / config.sampling_rate;

                ofs << config.cutoff_hz << ',' << config.resonance_k << ',' << freq_hz << ',' << amp
                    << ',' << config.sampling_rate << ',' << t_s << ',' << y << '\n';
            }
        }
    }
    finish_csv(ofs, path);
}

struct Case {
    using Config = nonlinear_cutoff_shift::Config;

    static void apply_overrides(Config& config, const CliOverrides& overrides) {
        if (overrides.sampling_rate > 0.0f) config.sampling_rate = overrides.sampling_rate;
        if (overrides.cutoff > 0.0f) config.cutoff_hz = overrides.cutoff;
        if (overrides.resonance_k.has_value()) config.resonance_k = *overrides.resonance_k;
        if (overrides.record_cycles > 0) config.record_cycles = overrides.record_cycles;
    }

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        nonlinear_cutoff_shift::write_csv<FilterT>(path, config);
    }
};

}  // namespace nonlinear_cutoff_shift
