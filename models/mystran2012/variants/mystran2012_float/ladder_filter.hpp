// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
// mystran (Teemu Voipio) non-linear zero-delay ladder filter.
//
// Float variant for benchmark ablation:
//   Keeps the original DSP structure but changes the internal arithmetic from
//   double to float to isolate precision-vs-structure effects.

#pragma once

#include <cmath>
#include <numbers>

namespace mystran2012_float {

class LadderFilter {
   public:
    static constexpr float VT = 0.026f;
    static constexpr float TWO_VT = 2.0f * VT;
    static constexpr float INV_TWO_VT = 1.0f / TWO_VT;

    static constexpr float MAX_RESONANCE_K = 4.5f;

    explicit LadderFilter(float sampling_rate) : sampling_rate_(sampling_rate) {
        clear();
        set_cutoff(1000.0f);
        set_resonance(0.0f);
    }

    void clear() {
        f_ = 0.0f;
        r_ = 0.0f;
        zi_ = 0.0f;
        s_[0] = s_[1] = s_[2] = s_[3] = 0.0f;
    }

    void set_cutoff(float cutoff_hz) {
        f_ = std::tan(std::numbers::pi_v<float> * cutoff_hz / sampling_rate_);
    }

    void set_resonance(float resonance_k) {
        r_ = resonance_k;
    }

    float process(float x) {
        x *= INV_TWO_VT;

        const float ih = 0.5f * (x + zi_);
        zi_ = x;

        const float t0 = tanh_x_dx(ih - r_ * s_[3]);
        const float t1 = tanh_x_dx(s_[0]);
        const float t2 = tanh_x_dx(s_[1]);
        const float t3 = tanh_x_dx(s_[2]);
        const float t4 = tanh_x_dx(s_[3]);

        const float g0 = 1.0f / (1.0f + f_ * t1);
        const float g1 = 1.0f / (1.0f + f_ * t2);
        const float g2 = 1.0f / (1.0f + f_ * t3);
        const float g3 = 1.0f / (1.0f + f_ * t4);

        const float f3 = f_ * t3 * g3;
        const float f2 = f_ * t2 * g2 * f3;
        const float f1 = f_ * t1 * g1 * f2;
        const float f0 = f_ * t0 * g0 * f1;

        const float y3 =
            (g3 * s_[3] + f3 * g2 * s_[2] + f2 * g1 * s_[1] + f1 * g0 * s_[0] + f0 * x) /
            (1.0f + r_ * f0);

        const float xx = t0 * (x - r_ * y3);
        const float y0 = t1 * g0 * (s_[0] + f_ * xx);
        const float y1 = t2 * g1 * (s_[1] + f_ * y0);
        const float y2 = t3 * g2 * (s_[2] + f_ * y1);

        s_[0] += 2.0f * f_ * (xx - y0);
        s_[1] += 2.0f * f_ * (y0 - y1);
        s_[2] += 2.0f * f_ * (y1 - y2);
        s_[3] += 2.0f * f_ * (y2 - t4 * y3);

        return y3 * TWO_VT;
    }

   private:
    static float tanh_x_dx(float x) {
        const float a = x * x;
        return ((a + 105.0f) * a + 945.0f) / ((15.0f * a + 420.0f) * a + 945.0f);
    }

    float sampling_rate_ = 48000.0f;
    float f_ = 0.0f;
    float r_ = 0.0f;
    float zi_ = 0.0f;
    float s_[4]{};
};

}  // namespace mystran2012_float
