// SPDX-License-Identifier: MIT
// Copyright (C) 2014 Stefano D'Angelo
// Copyright (c) 2026 Hiroyuki OYAMA
//
// D'Angelo & Valimaki (ICASSP 2013) improved virtual analog Moog ladder.
//
// Reference:
//   S. D'Angelo and V. Valimaki, "An improved virtual analog model of the
//   Moog ladder filter," Proc. IEEE ICASSP, 2013.
//   Paper and companion code page:
//   https://dangelo.audio/icassp13-ladder
//
// Provenance:
//   Direct C++ port of the author's Octave implementation
//   "moog_ladder_old.m" distributed by Stefano D'Angelo with the
//   ICASSP 2013 model.
//   Adapted to the LadderFilterModel interface (set_cutoff / set_resonance /
//   process / clear) used in this testbench.

#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <numbers>

namespace dangelo2013 {

class LadderFilter {
   public:
    static constexpr unsigned FILTER_ORDER = 4;
    static constexpr float THERMAL_VOLTAGE = 26.0e-3f;
    static constexpr float MAX_RESONANCE_K = std::numeric_limits<float>::infinity();

    explicit LadderFilter(float sampling_rate) : sampling_rate_(sampling_rate) {
        clear();
        set_cutoff(1000.0f);
        set_resonance(0.0f);
    }

    void clear() {
        s_tanh_.fill(0.0);
        s_integrator_.fill(0.0);
        s_feedback_ = 0.0;
    }

    void set_cutoff(float cutoff_hz) {
        cutoff_hz_ = std::clamp(cutoff_hz, 0.0f, 0.5f * sampling_rate_);
        update_coefficients();
    }

    void set_resonance(float resonance_k) {
        // moog_ladder_old.m limits K to [0, +inf).
        resonance_k_ = std::clamp(resonance_k, 0.0f, MAX_RESONANCE_K);
    }

    float process(float x) {
        const double y_in =
            std::tanh(vt2_inv_ * (static_cast<double>(x) + resonance_k_ * s_feedback_));

        const double d1 = g1_ * (y_in + s_tanh_[0]);
        const double v1 = d1 + s_integrator_[0];
        s_integrator_[0] = d1 + v1;
        // ICASSP 2013 reference uses tanh(v1..v3) (no 1/(2VT) here).
        s_tanh_[0] = std::tanh(v1);

        const double d2 = g_ * (s_tanh_[0] - s_tanh_[1]);
        const double v2 = d2 + s_integrator_[1];
        s_integrator_[1] = d2 + v2;
        s_tanh_[1] = std::tanh(v2);

        const double d3 = g_ * (s_tanh_[1] - s_tanh_[2]);
        const double v3 = d3 + s_integrator_[2];
        s_integrator_[2] = d3 + v3;
        s_tanh_[2] = std::tanh(v3);

        const double d4 = g4_ * (s_tanh_[2] - s_tanh_[3]);
        const double v4 = d4 + s_integrator_[3];
        s_integrator_[3] = d4 + v4;
        s_tanh_[3] = std::tanh(vt2_inv_ * v4);

        s_feedback_ = v4;
        return static_cast<float>(v4);
    }

   private:
    void update_coefficients() {
        const double omega = std::numbers::pi_v<double> * cutoff_hz_ / sampling_rate_;
        g_ = omega * (1.0 - omega) / (1.0 + omega);
        g1_ = -g_;
        g4_ = 2.0 * THERMAL_VOLTAGE * g_;
    }

    float sampling_rate_ = 48000.0f;
    float cutoff_hz_ = 1000.0f;
    float resonance_k_ = 0.0f;

    const double vt2_inv_ = 1.0 / (2.0 * THERMAL_VOLTAGE);

    double g_ = 0.0;
    double g1_ = 0.0;
    double g4_ = 0.0;

    // tanh state per stage (st1..st4 in moog_ladder_old.m)
    std::array<double, FILTER_ORDER> s_tanh_{};
    // bilinear-integrator state per stage (sd1..sd4 in moog_ladder_old.m)
    std::array<double, FILTER_ORDER> s_integrator_{};
    // feedback memory (sy in moog_ladder_old.m)
    double s_feedback_ = 0.0;
};

}  // namespace dangelo2013
