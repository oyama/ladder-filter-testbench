#pragma once

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <stdexcept>
#include <vector>

#include "../model_api.hpp"

namespace nonlinear_cutoff_shift {

// Amplitude sweep: 0.001–0.104 V (normalized 0.02–2 × 2VT)
inline constexpr int N_AMPS = 30;

inline std::vector<float> make_amps() {
    const float lo = 0.001f, hi = 0.104f;
    std::vector<float> amps(N_AMPS);
    for (int i = 0; i < N_AMPS; ++i) {
        amps[static_cast<std::size_t>(i)] =
            lo * std::pow(hi / lo, static_cast<float>(i) / static_cast<float>(N_AMPS - 1));
    }
    return amps;
}

struct Config {
    float sampling_rate = 48000.0f;
    float cutoff_hz     = 1000.0f;
    float resonance_k   = 2.0f;

    int   settle_cycles = 30;
    int   record_cycles = 10;
    float min_settle_s  = 0.05f;
    float min_record_s  = 0.02f;

    std::vector<float> amps = make_amps();

    // When true, scale input by 1/(2·VT) and output by 2·VT for models
    // that do not normalise internally (VT_NORMALIZED == false).
    bool vt_normalize = true;
};

// Non-uniform log-spaced sweep covering fc*0.2 to fc*1.0 (20 points).
// The nonlinear cutoff shift only moves the resonance peak downward from fc,
// Use a denser grid near fc while preserving coverage down to 0.2*fc for
// large-signal cases where the peak broadens and shifts downward.
inline std::vector<float> make_freqs(float cutoff_hz) {
    std::vector<float> freqs;
    freqs.reserve(20);

    const float lo1 = std::log10(cutoff_hz * 0.2f);
    const float hi1 = std::log10(cutoff_hz * 0.5f);
    for (int i = 0; i < 8; ++i) {
        freqs.push_back(std::pow(10.0f, lo1 + (hi1 - lo1) * static_cast<float>(i) / 7.0f));
    }

    const float lo2 = std::log10(cutoff_hz * 0.5f);
    const float hi2 = std::log10(cutoff_hz * 1.0f);
    for (int i = 1; i < 12; ++i) {
        freqs.push_back(std::pow(10.0f, lo2 + (hi2 - lo2) * static_cast<float>(i) / 11.0f));
    }

    return freqs;
}

template <LadderFilterModel FilterT>
inline void write_csv(const std::filesystem::path& path, const Config& config) {
    std::filesystem::create_directories(path.parent_path());

    std::ofstream ofs(path);
    if (!ofs)
        throw std::runtime_error("Failed to open output CSV: " + path.string());

    ofs << "cutoff_hz,resonance_k,freq_hz,input_amp,sampling_rate,time_s,output_v\n";
    ofs << std::setprecision(9);

    const float two_pi = 2.0f * static_cast<float>(M_PI);
    const std::vector<float> freqs = make_freqs(config.cutoff_hz);

    constexpr float TWO_VT     = 2.0f * 0.026f;
    constexpr float INV_TWO_VT = 1.0f / TWO_VT;
    const float in_scale  = (!FilterT::VT_NORMALIZED && config.vt_normalize) ? INV_TWO_VT : 1.0f;
    const float out_scale = (!FilterT::VT_NORMALIZED && config.vt_normalize) ? TWO_VT     : 1.0f;

    for (float amp : config.amps) {
        for (float freq_hz : freqs) {
            const float period        = 1.0f / freq_hz;
            const int settle_samples  = static_cast<int>(
                std::max(config.min_settle_s, config.settle_cycles * period)
                * config.sampling_rate);
            const int record_samples  = static_cast<int>(
                std::max(config.min_record_s, config.record_cycles * period)
                * config.sampling_rate);

            FilterT filter(config.sampling_rate);
            filter.clear();
            filter.set_cutoff(config.cutoff_hz);
            filter.set_resonance(config.resonance_k);

            // Settling phase — run filter but do not record
            for (int n = 0; n < settle_samples; ++n) {
                const float t = static_cast<float>(n) / config.sampling_rate;
                filter.process(amp * std::sin(two_pi * freq_hz * t) * in_scale);
            }

            // Record phase — output steady-state samples
            for (int n = 0; n < record_samples; ++n) {
                const float t   = static_cast<float>(settle_samples + n) / config.sampling_rate;
                const float x   = amp * std::sin(two_pi * freq_hz * t);
                const float y   = filter.process(x * in_scale) * out_scale;
                const float t_s = static_cast<float>(n) / config.sampling_rate;

                ofs << config.cutoff_hz    << ','
                    << config.resonance_k  << ','
                    << freq_hz             << ','
                    << amp                 << ','
                    << config.sampling_rate << ','
                    << t_s                 << ','
                    << y                   << '\n';
            }
        }
    }
}

struct Case {
    using Config = nonlinear_cutoff_shift::Config;

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        nonlinear_cutoff_shift::write_csv<FilterT>(path, config);
    }
};

}  // namespace nonlinear_cutoff_shift
