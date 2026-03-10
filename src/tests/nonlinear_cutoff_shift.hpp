#pragma once

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <limits>
#include <stdexcept>
#include <vector>

#include "../model_api.hpp"

namespace nonlinear_cutoff_shift {

// Amplitude sweep: 0.001–0.104 V (normalized 0.02–2 × 2VT)
inline std::vector<float> make_amps(int n = 40) {
    const float lo = 0.001f, hi = 0.104f;
    std::vector<float> amps(static_cast<std::size_t>(n));
    for (int i = 0; i < n; ++i) {
        amps[static_cast<std::size_t>(i)] =
            lo * std::pow(hi / lo, static_cast<float>(i) / static_cast<float>(n - 1));
    }
    return amps;
}

struct Config {
    float sampling_rate = 48000.0f;
    float cutoff_hz     = 1000.0f;
    float resonance_k   = 2.0f;

    // Settling / recording: number of input-frequency cycles
    int   settle_cycles = 30;
    int   record_cycles = 10;
    float min_settle_s  = 0.05f;   // lower bound for very-high-frequency points
    float min_record_s  = 0.02f;

    // Amplitude sweep: log-spaced, coarser than SPICE reference (40 points)
    std::vector<float> amps = make_amps(40);

    // When true, scale input by 1/(2·VT) and output by 2·VT for models
    // that do not normalise internally (VT_NORMALIZED == false).
    // Aligns the saturation operating point with the SPICE BJT reference.
    // Set to false to compare raw (un-normalised) behaviour.
    bool vt_normalize = true;
};

// Log-spaced frequency sweep covering fc*0.1 to fc*2.5 (71 points).
// Log-spacing ensures uniform resolution on the log axis regardless of
// where the resonance peak falls — critical because the peak can shift
// down to ~0.25*fc at large input amplitudes.
inline std::vector<float> make_freqs(float cutoff_hz, int n = 71) {
    const float lo = std::log10(cutoff_hz * 0.1f);
    const float hi = std::log10(cutoff_hz * 2.5f);
    std::vector<float> freqs(static_cast<std::size_t>(n));
    for (int i = 0; i < n; ++i) {
        freqs[static_cast<std::size_t>(i)] =
            std::pow(10.0f, lo + (hi - lo) * static_cast<float>(i) / static_cast<float>(n - 1));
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

    ofs << "freq_hz,input_amp,gain_db\n";
    ofs << std::setprecision(9);

    const float two_pi = 2.0f * static_cast<float>(M_PI);
    const std::vector<float> freqs = make_freqs(config.cutoff_hz);

    for (float amp : config.amps) {
        for (float freq_hz : freqs) {
            const float period      = 1.0f / freq_hz;
            const int settle_samples = static_cast<int>(
                std::max(config.min_settle_s, config.settle_cycles * period)
                * config.sampling_rate);
            const int record_samples = static_cast<int>(
                std::max(config.min_record_s, config.record_cycles * period)
                * config.sampling_rate);
            const int total_samples  = settle_samples + record_samples;

            // VT normalisation: scale input by 1/(2·VT), scale output back by 2·VT.
            // Applied only to models that do not normalise internally.
            constexpr float TWO_VT     = 2.0f * 0.026f;
            constexpr float INV_TWO_VT = 1.0f / TWO_VT;
            const float in_scale  = (!FilterT::VT_NORMALIZED && config.vt_normalize) ? INV_TWO_VT : 1.0f;
            const float out_scale = (!FilterT::VT_NORMALIZED && config.vt_normalize) ? TWO_VT     : 1.0f;

            FilterT filter(config.sampling_rate);
            filter.clear();
            filter.set_cutoff(config.cutoff_hz);
            filter.set_resonance(config.resonance_k);

            float max_out = -std::numeric_limits<float>::infinity();
            float min_out =  std::numeric_limits<float>::infinity();

            for (int n = 0; n < total_samples; ++n) {
                const float t        = static_cast<float>(n) / config.sampling_rate;
                const float input_v  = amp * std::sin(two_pi * freq_hz * t);
                const float output_v = filter.process(input_v * in_scale) * out_scale;

                if (n >= settle_samples) {
                    max_out = std::max(max_out, output_v);
                    min_out = std::min(min_out, output_v);
                }
            }

            const float amplitude_out = (max_out - min_out) / 2.0f;
            float gain_db;
            if (amplitude_out > 0.0f) {
                gain_db = 20.0f * std::log10(amplitude_out / amp);
            } else {
                gain_db = std::numeric_limits<float>::quiet_NaN();
            }

            ofs << freq_hz << ',' << amp << ',' << gain_db << '\n';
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
