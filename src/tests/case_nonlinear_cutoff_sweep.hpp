#pragma once

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <stdexcept>

#include "../model_api.hpp"

namespace nonlinear_cutoff_sweep {

struct Config {
    float sampling_rate    = 48000.0f;
    float cutoff_start_hz  = 20.0f;
    float cutoff_end_hz    = 15000.0f;
    float resonance_k      = 3.5f;
    float input_amp        = 0.1f;
    float input_freq       = 130.81278265f;  // C3
    float duration_s       = 4.0f;
};

inline float cutoff_at_time(const Config& config, float time_s) {
    const float ratio = config.cutoff_end_hz / config.cutoff_start_hz;
    const float phase = std::clamp(time_s / config.duration_s, 0.0f, 1.0f);
    return config.cutoff_start_hz * std::exp(std::log(ratio) * phase);
}

template <LadderFilterModel FilterT>
inline void write_csv(const std::filesystem::path& path, const Config& config) {
    std::filesystem::create_directories(path.parent_path());

    std::ofstream ofs(path);
    if (!ofs)
        throw std::runtime_error("Failed to open output CSV: " + path.string());

    ofs << "cutoff_hz,resonance_k,freq_hz,input_amp,sampling_rate,num_samples,time_s,output_v\n";
    ofs << std::setprecision(9);

    const int num_samples = static_cast<int>(std::round(config.duration_s * config.sampling_rate));
    const float dt = 1.0f / config.sampling_rate;

    FilterT filter(config.sampling_rate);
    filter.clear();
    filter.set_resonance(config.resonance_k);

    for (int n = 0; n < num_samples; ++n) {
        const float time_s = static_cast<float>(n) * dt;
        const float cutoff_hz = cutoff_at_time(config, time_s);
        const float phase = std::fmod(config.input_freq * time_s, 1.0f);
        const float saw = config.input_amp * (2.0f * phase - 1.0f);

        filter.set_cutoff(cutoff_hz);
        const float out = filter.process(saw);

        ofs << cutoff_hz           << ','
            << config.resonance_k  << ','
            << config.input_freq   << ','
            << config.input_amp    << ','
            << config.sampling_rate << ','
            << num_samples         << ','
            << time_s              << ','
            << out                 << '\n';
    }
}

struct Case {
    using Config = nonlinear_cutoff_sweep::Config;

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        nonlinear_cutoff_sweep::write_csv<FilterT>(path, config);
    }
};

}  // namespace nonlinear_cutoff_sweep
