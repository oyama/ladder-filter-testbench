#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <cmath>
#include <numbers>
#include <vector>

// Generate an Exponential Sine Sweep (ESS) signal.
// Farina (2000): phi(t) = 2*pi * f_start * L * (exp(t/L) - 1), L = T / ln(f_end/f_start).
inline std::vector<float> make_ess_input(float f_start, float f_end, float duration, float fs,
                                         float amp, std::size_t num_samples) {
    const float L = duration / std::log(f_end / f_start);
    std::vector<float> x(num_samples);
    for (std::size_t n = 0; n < num_samples; ++n) {
        const float t = static_cast<float>(n) / fs;
        const float phase =
            2.0f * std::numbers::pi_v<float> * f_start * L * (std::exp(t / L) - 1.0f);
        x[n] = amp * std::sin(phase);
    }
    return x;
}
