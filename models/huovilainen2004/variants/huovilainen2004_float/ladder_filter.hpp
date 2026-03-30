// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>

namespace huovilainen2004_float {

class LadderFilter {
   public:
    static constexpr float VT = 0.026f;
    static constexpr float TWO_VT = 2.0f * VT;
    static constexpr float INV_TWO_VT = 1.0f / TWO_VT;
    static constexpr int OVERSAMPLE = 2;
    static constexpr float MAX_RESONANCE_K = 4.5f;

    explicit LadderFilter(float sampling_rate) : sampling_rate_(sampling_rate) {
        clear();
        set_cutoff(1000.0f);
        set_resonance(0.0f);
    }

    void clear() {
        delay_.fill(0.0f);
        stage_tanh_.fill(0.0f);
        delay_4_ = 0.0f;
        delay_5_ = 0.0f;
    }

    void set_cutoff(float cutoff_hz) {
        cutoff_hz_ = std::clamp(cutoff_hz, 0.0f, sampling_rate_);
        update_coefficients();
    }

    void set_resonance(float resonance_k) {
        resonance_k_ = std::clamp(resonance_k, 0.0f, MAX_RESONANCE_K);
        update_coefficients();
    }

    float process(float x) {
        const float input = x;

        for (int j = 0; j < OVERSAMPLE; ++j) {
            const float x0 = input - res_quad_ * delay_5_;

            const float tanh_x0 = std::tanh(x0 * INV_TWO_VT);
            const float s0 = delay_[0] + tune_ * (tanh_x0 - stage_tanh_[0]);
            delay_[0] = s0;
            stage_tanh_[0] = std::tanh(s0 * INV_TWO_VT);

            for (int k = 1; k <= 2; ++k) {
                const float sk = delay_[k] + tune_ * (stage_tanh_[k - 1] - stage_tanh_[k]);
                delay_[k] = sk;
                stage_tanh_[k] = std::tanh(sk * INV_TWO_VT);
            }

            const float s3 =
                delay_[3] + tune_ * (stage_tanh_[2] - std::tanh(delay_[3] * INV_TWO_VT));
            delay_[3] = s3;

            delay_5_ = 0.5f * (s3 + delay_4_);
            delay_4_ = s3;
        }

        return delay_5_;
    }

   private:
    void update_coefficients() {
        const float fc = cutoff_hz_ / sampling_rate_;
        const float f = fc * 0.5f;
        tune_ = (1.0f - std::exp(-2.0f * std::numbers::pi_v<float> * f)) * TWO_VT;
        res_quad_ = resonance_k_;
    }

    float sampling_rate_;
    float cutoff_hz_ = 1000.0f;
    float resonance_k_ = 0.0f;

    float tune_ = 0.0f;
    float res_quad_ = 0.0f;

    std::array<float, 4> delay_{};
    std::array<float, 3> stage_tanh_{};
    float delay_4_ = 0.0f;
    float delay_5_ = 0.0f;
};

}  // namespace huovilainen2004_float
