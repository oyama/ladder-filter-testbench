#pragma once

#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <stdexcept>
#include <vector>

#include "../model_api.hpp"

namespace nonlinear_harmonic_spectra {

struct Config {
    float sampling_rate = 48000.0f * 8.0f;  // 384 kHz — needed to capture high harmonics
    float cutoff_hz     = 1000.0f;
    float resonance_k   = 4.0f;
    float input_amp     = 0.1f;
    float duration      = 2.0f;
    float f_start       = 20.0f;
    float f_end         = 100000.0f;
    // When true, scale input by 1/(2·VT) and output by 2·VT for models
    // that do not normalise internally (VT_NORMALIZED == false).
    // Aligns the saturation operating point with the SPICE BJT reference.
    // Set to false to compare raw (un-normalised) behaviour.
    bool  vt_normalize  = true;
};

template <LadderFilterModel FilterT>
inline void write_csv(const std::filesystem::path& path, const Config& config) {
    std::filesystem::create_directories(path.parent_path());

    std::ofstream ofs(path);
    if (!ofs) {
        throw std::runtime_error("Failed to open output CSV: " + path.string());
    }

    ofs << "cutoff_hz,resonance_k,input_amp,sampling_rate,num_samples,time_s,output_v\n";
    ofs << std::setprecision(9);

    const int   num_samples = static_cast<int>(config.sampling_rate * config.duration);
    const float dt          = 1.0f / config.sampling_rate;
    const float two_pi      = 2.0f * static_cast<float>(M_PI);

    // Cap f_end at 45 % of Nyquist to avoid aliasing at any sample rate.
    // At 44.1 kHz (Teensy) this gives ~19.8 kHz; at 384 kHz it is ~86.4 kHz,
    // well above config.f_end (100 kHz), so higher-rate models are unaffected.
    const float f_end = std::min(config.f_end, config.sampling_rate * 0.45f);

    // Farina (2000): L = T / ln(f_end / f_start)
    const double L = static_cast<double>(config.duration)
                   / std::log(static_cast<double>(f_end)
                              / static_cast<double>(config.f_start));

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

    for (int n = 0; n < num_samples; ++n) {
        const double t     = static_cast<double>(n) * dt;
        // phi(t) = 2*pi * f_start * L * (exp(t/L) - 1)
        const double phi   = two_pi * config.f_start * L * (std::exp(t / L) - 1.0);
        const float input_v  = config.input_amp * static_cast<float>(std::sin(phi));
        const float output_v = filter.process(input_v * in_scale) * out_scale;

        ofs << config.cutoff_hz     << ','
            << config.resonance_k   << ','
            << config.input_amp     << ','
            << config.sampling_rate << ','
            << num_samples          << ','
            << t                    << ','
            << output_v             << '\n';
    }
}

struct Case {
    using Config = nonlinear_harmonic_spectra::Config;

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        nonlinear_harmonic_spectra::write_csv<FilterT>(path, config);
    }
};

}  // namespace nonlinear_harmonic_spectra
