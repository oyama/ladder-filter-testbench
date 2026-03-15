// SPDX-License-Identifier: MIT
// Copyright (C) 2014 Stefano D'Angelo
// Copyright (c) 2026 Hiroyuki OYAMA
//
// D'Angelo & Välimäki (2014) non-linear Moog ladder filter.
//
// Reference:
//   L. D. D'Angelo and L. Välimäki, "Generalized Moog Ladder Filter:
//   Part II — Explicit Nonlinear Model Through a Novel Delay-Free Loop
//   Implementation Method," IEEE/ACM Trans. Audio Speech Lang. Process.,
//   vol. 22, no. 12, pp. 1873–1883, Dec. 2014.
//
// Provenance:
//   C++ port of the Octave reference implementation published by
//   Stefano D'Angelo at https://dangelo.audio/taslp-ladder-part2
//   Adapted to the LadderFilterModel interface (set_cutoff / set_resonance /
//   process / clear) used in this testbench.

#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>

namespace dangelo2014 {

class LadderFilter {
public:
    static constexpr unsigned FILTER_ORDER = 4;
    static constexpr float THERMAL_VOLTAGE = 26.0e-3f;
    static constexpr float MAX_RESONANCE_K = 4.5f;

    explicit LadderFilter(float sampling_rate)
        : sampling_rate_(sampling_rate) {
        clear();
        set_cutoff(1000.0f);
        set_resonance(0.0f);
    }

    void clear() {
        s_integrator_.fill(0.0f);
        s_stage_.fill(0.0f);
        s_feedback_.fill(0.0f);
        r_feedback_.fill(0.0f);
        q_feedback_.fill(0.0f);
    }

    void set_cutoff(float cutoff_hz) {
        cutoff_hz_ = std::clamp(cutoff_hz, 0.0f, 0.5f * sampling_rate_);
        update_coefficients();
    }

    void set_resonance(float resonance_k) {
        resonance_k_ = std::clamp(resonance_k, 0.0f, MAX_RESONANCE_K);
        update_coefficients();
    }

    float process(float x) {
        float y_out = 0.0f;
        float y_nl = std::tanh(k0g_ * (x + s_feedback_[0]));

        for (unsigned stage = 0; stage < FILTER_ORDER; ++stage) {
            const float y_in = y_nl;
            const float y_delta = k0s_ * (y_in + s_stage_[stage]);

            y_out = y_delta + s_integrator_[stage];
            y_nl = std::tanh(vt2_inv_ * y_out);

            s_integrator_[stage] = y_delta + y_out;
            s_stage_[stage] = r1s_ * y_in - q0s_ * y_nl;
        }

        const float output = -y_out;  // Negate to match positive-input → positive-output convention; the differential input stage of the physical circuit inverts polarity.
        const float feedback = resonance_k_ * y_out;

        for (unsigned stage = 0; stage < FILTER_ORDER - 1; ++stage) {
            s_feedback_[stage] =
                r_feedback_[stage] * x +
                q_feedback_[stage] * feedback +
                s_feedback_[stage + 1];
        }

        s_feedback_[FILTER_ORDER - 1] =
            r_feedback_[FILTER_ORDER - 1] * x +
            q_feedback_[FILTER_ORDER - 1] * feedback;

        return output;
    }

private:
    static float alpha_n_k(unsigned n, float k) {
        if (n == 1u) {
            return 1.0f + k;
        }

        const float inv_n = 1.0f / static_cast<float>(n);
        const float k_1n = std::pow(k, inv_n);
        const float k_2n = k_1n * k_1n;
        const float c = std::cos(std::numbers::pi_v<float> / static_cast<float>(n));
        const float inside = 1.0f + k_2n - 2.0f * k_1n * c;
        return std::sqrt(std::max(inside, 0.0f));
    }

    void update_coefficients() {
        const float alpha = std::max(alpha_n_k(FILTER_ORDER, resonance_k_), 1.0e-20f);
        const float fc_comp = cutoff_hz_ * alpha;
        const float g = std::tan(std::numbers::pi_v<float> / sampling_rate_ * fc_comp) / alpha;

        const float p0s = 1.0f / (1.0f + g);
        const float q0s = 1.0f - g;
        const float r1s = -g;
        const float k0s = vt2_ * g * p0s;

        p0s_ = p0s;
        q0s_ = q0s;
        r1s_ = r1s;
        k0s_ = k0s;

        const float one_minus_p0s = 1.0f - p0s;
        const float g_n = std::pow(one_minus_p0s, static_cast<float>(FILTER_ORDER));
        const float k_g_n = resonance_k_ * g_n;
        const float p0g = 1.0f / (1.0f + k_g_n);

        constexpr std::array<float, FILTER_ORDER> BINOMIAL = {4.0f, 6.0f, 4.0f, 1.0f};
        const float base = (g - 1.0f) * p0s;

        for (unsigned stage = 1; stage <= FILTER_ORDER; ++stage) {
            const float rg = -BINOMIAL[stage - 1] * k_g_n;
            const float qg =
                rg - BINOMIAL[stage - 1] * std::pow(base, static_cast<float>(stage));

            r_feedback_[stage - 1] = rg;
            q_feedback_[stage - 1] = qg;
        }

        k0g_ = -vt2_inv_ * p0g;
    }

    float sampling_rate_ = 48000.0f * 1.0f;
    float cutoff_hz_ = 1000.0f;
    float resonance_k_ = 0.0f;

    const float vt2_ = 2.0f * THERMAL_VOLTAGE;
    const float vt2_inv_ = 1.0f / (2.0f * THERMAL_VOLTAGE);

    float p0s_ = 0.0f;
    float q0s_ = 0.0f;
    float r1s_ = 0.0f;
    float k0s_ = 0.0f;
    float k0g_ = 0.0f;

    std::array<float, FILTER_ORDER> s_integrator_{};
    std::array<float, FILTER_ORDER> s_stage_{};
    std::array<float, FILTER_ORDER> s_feedback_{};
    std::array<float, FILTER_ORDER> r_feedback_{};
    std::array<float, FILTER_ORDER> q_feedback_{};
};

}  // namespace dangelo2014
