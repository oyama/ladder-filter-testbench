#pragma once

#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <stdexcept>
#include <vector>

#include "../model_api.hpp"

namespace linear_resonance_peak {

struct Config {
    float sampling_rate    = 48000.0f;  // 48 kHz
    int   num_samples      = 262144;  // 2^18 for FFT convenience
    float cutoff_start_hz  = 27.5f;
    float cutoff_end_hz    = 4186.009f;  // C8
    int   steps_per_octave = 4;  // 1/4 octave steps for digital models
    float resonance_k      = 2.0f;
    float input_amp        = 0.01f;
};

inline std::vector<float> cutoff_frequencies(const Config& config) {
    std::vector<float> fcs;
    const float log_start = std::log2(config.cutoff_start_hz);
    const float log_end   = std::log2(config.cutoff_end_hz);
    const int   n_steps   = static_cast<int>(
        std::lround((log_end - log_start) * config.steps_per_octave));
    for (int i = 0; i <= n_steps; ++i) {
        fcs.push_back(config.cutoff_start_hz
            * std::pow(2.0f, static_cast<float>(i) / config.steps_per_octave));
    }
    return fcs;
}

inline std::vector<float> make_impulse_input(float input_amp, int num_samples) {
    std::vector<float> input(static_cast<std::size_t>(num_samples), 0.0f);
    if (!input.empty()) {
        input[0] = input_amp;
    }
    return input;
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

    const float dt = 1.0f / config.sampling_rate;
    const std::vector<float> fcs = cutoff_frequencies(config);

    for (float cutoff_hz : fcs) {
        FilterT filter(config.sampling_rate);
        filter.clear();
        filter.set_cutoff(cutoff_hz);
        filter.set_resonance(config.resonance_k);

        std::vector<float> input_v = make_impulse_input(config.input_amp, config.num_samples);

        for (int n = 0; n < config.num_samples; ++n) {
            const float output_v = filter.process(input_v[static_cast<std::size_t>(n)]);

            ofs
                << cutoff_hz << ','
                << config.resonance_k << ','
                << config.input_amp << ','
                << config.sampling_rate << ','
                << config.num_samples << ','
                << static_cast<float>(n) * dt << ','
                << input_v[static_cast<std::size_t>(n)] << ','
                << output_v << '\n';
        }
    }
}

struct Case {
    using Config = linear_resonance_peak::Config;

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        linear_resonance_peak::write_csv<FilterT>(path, config);
    }
};

}  // namespace linear_resonance_peak
