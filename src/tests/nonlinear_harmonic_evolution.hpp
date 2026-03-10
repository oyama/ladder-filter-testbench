#pragma once

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <stdexcept>
#include <vector>

#include "../model_api.hpp"

namespace nonlinear_harmonic_evolution {

// Linear amplitude sweep: 0.001–0.390 V in 40 steps (matches old test8).
inline std::vector<float> make_amps(int n = 40) {
    const float lo = 0.001f, hi = 0.390f;
    std::vector<float> amps(static_cast<std::size_t>(n));
    for (int i = 0; i < n; ++i)
        amps[static_cast<std::size_t>(i)] =
            lo + (hi - lo) * static_cast<float>(i) / static_cast<float>(n - 1);
    return amps;
}

struct Config {
    float sampling_rate  = 48000.0f;   // 48 kHz — sufficient to capture H1-H9 of 130 Hz
    float cutoff_hz      = 1000.0f;
    float input_freq     = 130.8f;     // C3
    int   n_harmonics    = 9;
    std::vector<float> resonance_ks = {0.0f, 1.0f, 2.0f, 3.0f, 4.0f};
    std::vector<float> amps         = make_amps(40);
    int   settle_cycles  = 20;
    int   record_cycles  = 10;
    float min_settle_s   = 0.10f;
    float min_record_s   = 0.05f;
    // When true, scale input by 1/(2·VT) and output by 2·VT for models
    // that do not normalise internally (VT_NORMALIZED == false).
    bool  vt_normalize   = true;
};

template <LadderFilterModel FilterT>
inline void write_csv(const std::filesystem::path& path, const Config& config) {
    std::filesystem::create_directories(path.parent_path());

    std::ofstream ofs(path);
    if (!ofs)
        throw std::runtime_error("Failed to open output CSV: " + path.string());

    ofs << "cutoff_hz,resonance_k,input_freq,input_amp,sampling_rate,num_samples,time_s,output_v\n";
    ofs << std::setprecision(9);

    constexpr float TWO_VT     = 2.0f * 0.026f;
    constexpr float INV_TWO_VT = 1.0f / TWO_VT;
    const float in_scale  = (!FilterT::VT_NORMALIZED && config.vt_normalize) ? INV_TWO_VT : 1.0f;
    const float out_scale = (!FilterT::VT_NORMALIZED && config.vt_normalize) ? TWO_VT     : 1.0f;

    const float dt = 1.0f / config.sampling_rate;

    for (float k : config.resonance_ks) {
        for (float amp : config.amps) {
            const float period = 1.0f / config.input_freq;
            const int settle_samples = static_cast<int>(
                std::max(config.min_settle_s, config.settle_cycles * period)
                * config.sampling_rate);
            // Use an exact integer number of periods so the recording window
            // aligns with the sawtooth cycle — important for clean FFT analysis.
            const int record_samples = static_cast<int>(std::round(
                std::max(config.min_record_s, config.record_cycles * period)
                * config.sampling_rate));

            FilterT filter(config.sampling_rate);
            filter.clear();
            filter.set_cutoff(config.cutoff_hz);
            filter.set_resonance(k);

            // Settle — track continuous phase to avoid phase jumps at record start.
            float t_global = 0.0f;
            for (int n = 0; n < settle_samples; ++n) {
                const float phase = std::fmod(config.input_freq * t_global, 1.0f);
                const float saw   = amp * (2.0f * phase - 1.0f);
                filter.process(saw * in_scale);
                t_global += dt;
            }

            // Record
            for (int n = 0; n < record_samples; ++n) {
                const float t_rec = static_cast<float>(n) * dt;
                const float phase = std::fmod(config.input_freq * t_global, 1.0f);
                const float saw   = amp * (2.0f * phase - 1.0f);
                const float out   = filter.process(saw * in_scale) * out_scale;

                ofs << config.cutoff_hz     << ','
                    << k                    << ','
                    << config.input_freq    << ','
                    << amp                  << ','
                    << config.sampling_rate << ','
                    << record_samples       << ','
                    << t_rec                << ','
                    << out                  << '\n';

                t_global += dt;
            }
        }
    }
}

struct Case {
    using Config = nonlinear_harmonic_evolution::Config;

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        nonlinear_harmonic_evolution::write_csv<FilterT>(path, config);
    }
};

}  // namespace nonlinear_harmonic_evolution
