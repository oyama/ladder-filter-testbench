#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <stdexcept>
#include <vector>

#include "../model_api.hpp"
#include "ess_utils.hpp"
#include "cli_overrides.hpp"
#include "csv_utils.hpp"

namespace linear_cutoff_accuracy {

struct Config {
    float sampling_rate = 96000.0f;
    float cutoff_start_hz = 27.5f;
    float cutoff_end_hz = 4186.009f;  // C8
    int steps_per_octave = 4;
    float resonance_k = 2.0f;
    float input_amp = 0.01f;
    float f_start = 10.0f;
    float f_end = 20000.0f;
    float duration = 1.0f;
};

inline std::vector<float> cutoff_frequencies(const Config& config) {
    std::vector<float> fcs;
    const float log_start = std::log2(config.cutoff_start_hz);
    const float log_end = std::log2(config.cutoff_end_hz);
    const int n_steps =
        static_cast<int>(std::lround((log_end - log_start) * config.steps_per_octave));
    for (int i = 0; i <= n_steps; ++i) {
        fcs.push_back(config.cutoff_start_hz *
                      std::pow(2.0f, static_cast<float>(i) / config.steps_per_octave));
    }
    return fcs;
}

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

    const std::size_t num_samples =
        static_cast<std::size_t>(std::lround(config.sampling_rate * config.duration));
    const float dt = 1.0f / config.sampling_rate;
    const std::vector<float> fcs = cutoff_frequencies(config);

    for (float cutoff_hz : fcs) {
        FilterT filter(config.sampling_rate);
        filter.clear();
        filter.set_cutoff(cutoff_hz);
        filter.set_resonance(config.resonance_k);

        const std::vector<float> input_v =
            make_ess_input(config.f_start, config.f_end, config.duration, config.sampling_rate,
                           config.input_amp, num_samples);

        for (std::size_t n = 0; n < num_samples; ++n) {
            const float output_v = filter.process(input_v[n]);

            ofs << cutoff_hz << ',' << config.resonance_k << ',' << config.input_amp << ','
                << config.sampling_rate << ',' << num_samples << ',' << static_cast<float>(n) * dt
                << ',' << input_v[n] << ',' << output_v << '\n';
        }
    }
    finish_csv(ofs, path);
}

struct Case {
    using Config = linear_cutoff_accuracy::Config;

    static void apply_overrides(Config& config, const CliOverrides& overrides) {
        if (overrides.sampling_rate > 0.0f) config.sampling_rate = overrides.sampling_rate;
        if (overrides.cutoff_start > 0.0f) config.cutoff_start_hz = overrides.cutoff_start;
        if (overrides.cutoff_end > 0.0f) config.cutoff_end_hz = overrides.cutoff_end;
        if (overrides.steps_per_octave > 0) config.steps_per_octave = overrides.steps_per_octave;
        if (overrides.resonance_k.has_value()) config.resonance_k = *overrides.resonance_k;
        if (overrides.input_amp.has_value()) config.input_amp = *overrides.input_amp;
        if (overrides.duration > 0.0f) config.duration = overrides.duration;
        if (overrides.f_start > 0.0f) config.f_start = overrides.f_start;
        if (overrides.f_end > 0.0f) config.f_end = overrides.f_end;
    }

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        linear_cutoff_accuracy::write_csv<FilterT>(path, config);
    }
};

}  // namespace linear_cutoff_accuracy
