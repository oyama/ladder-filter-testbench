#pragma once

#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <stdexcept>
#include <vector>

#include "../model_api.hpp"

namespace linear_response_shape {

struct Config {
    float sampling_rate = 48000.0f * 8.0f;
    float duration_s = 2.7f;
    float cutoff_start_hz = 27.5f;
    int cutoff_octave_count = 9;
    float resonance_k = 2.0f;
    float input_amp = 0.01f;
};

inline int compute_num_samples(float sampling_rate, float duration_s) {
    return static_cast<int>(std::lround(sampling_rate * duration_s));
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

    const int num_samples = compute_num_samples(config.sampling_rate, config.duration_s);
    const float dt = 1.0f / config.sampling_rate;

    for (int octave = 0; octave < config.cutoff_octave_count; ++octave) {
        const float cutoff_hz =
            config.cutoff_start_hz * std::pow(2.0f, static_cast<float>(octave));

        FilterT filter(config.sampling_rate);
        filter.clear();
        filter.set_cutoff(cutoff_hz);
        filter.set_resonance(config.resonance_k);

        std::vector<float> input_v = make_impulse_input(config.input_amp, num_samples);

        for (int n = 0; n < num_samples; ++n) {
            const float output_v = filter.process(input_v[static_cast<std::size_t>(n)]);

            ofs
                << cutoff_hz << ','
                << config.resonance_k << ','
                << config.input_amp << ','
                << config.sampling_rate << ','
                << num_samples << ','
                << static_cast<float>(n) * dt << ','
                << input_v[static_cast<std::size_t>(n)] << ','
                << output_v << '\n';
        }
    }
}

struct Case {
    using Config = linear_response_shape::Config;

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        linear_response_shape::write_csv<FilterT>(path, config);
    }
};

}  // namespace linear_response_shape
