// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

// Huovilainen (2004) nonlinear Moog ladder filter — tanh_ilut variant.
//
// Ablation study: identical algorithm and structure to huovilainen2004_float,
// but std::tanh replaced by a 128-entry LUT + linear interpolation.
// Isolates the tanh cost from the double→float conversion effect.
//
// tanh calls per sample: 5 per oversample iteration × 2 = 10 total.

#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>

namespace huovilainen2004_lut {

#if (defined(__arm__) || defined(__aarch64__)) && !defined(__APPLE__)
#  define HUOVILAINEN_LUT_ATTR __attribute__((section(".data")))
#else
#  define HUOVILAINEN_LUT_ATTR
#endif

static HUOVILAINEN_LUT_ATTR float tanh_lut_tbl[128] = {
    0.0000000000f, 0.0314856544f, 0.0629089400f, 0.0942079872f,
    0.1253219098f, 0.1561912596f, 0.1867584735f, 0.2169682980f,
    0.2467681915f, 0.2761085927f, 0.3049432337f, 0.3332294524f,
    0.3609282374f, 0.3880046010f, 0.4144273400f, 0.4401694536f,
    0.4652077854f, 0.4895232022f, 0.5131005049f, 0.5359280705f,
    0.5579980016f, 0.5793058276f, 0.5998503566f, 0.6196331978f,
    0.6386589408f, 0.6569345593f, 0.6744694710f, 0.6912751198f,
    0.7073647380f, 0.7227533460f, 0.7374571562f, 0.7514936328f,
    0.7648812532f, 0.7776392102f, 0.7897872925f, 0.8013459444f,
    0.8123356700f, 0.8227772117f, 0.8326914310f, 0.8420990109f,
    0.8510206938f, 0.8594767451f, 0.8674871325f, 0.8750716448f,
    0.8822494149f, 0.8890391588f, 0.8954591155f, 0.9015269876f,
    0.9072598815f, 0.9126743674f, 0.9177863598f, 0.9226112366f,
    0.9271637201f, 0.9314578772f, 0.9355074167f, 0.9393251538f,
    0.9429236054f, 0.9463145137f, 0.9495092630f, 0.9525184631f,
    0.9553524852f, 0.9580209851f, 0.9605332017f, 0.9628978968f,
    0.9651234150f, 0.9672177434f, 0.9691882133f, 0.9710420370f,
    0.9727858305f, 0.9744259715f, 0.9759684801f, 0.9774190187f,
    0.9787829518f, 0.9800653458f, 0.9812709093f, 0.9824042320f,
    0.9834695458f, 0.9844709039f, 0.9854120016f, 0.9862965345f,
    0.9871277213f, 0.9879088402f, 0.9886428118f, 0.9893324375f,
    0.9899803996f, 0.9905892611f, 0.9911612272f, 0.9916985631f,
    0.9922034144f, 0.9926776290f, 0.9931231141f, 0.9935415983f,
    0.9939346910f, 0.9943038821f, 0.9946507215f, 0.9949764609f,
    0.9952824116f, 0.9955698252f, 0.9958397150f, 0.9960932136f,
    0.9963312745f, 0.9965548515f, 0.9967648387f, 0.9969620109f,
    0.9971472621f, 0.9973211884f, 0.9974845052f, 0.9976378679f,
    0.9977819324f, 0.9979172349f, 0.9980442524f, 0.9981635213f,
    0.9982755184f, 0.9983807206f, 0.9984794855f, 0.9985722899f,
    0.9986593723f, 0.9987411499f, 0.9988179803f, 0.9988901019f,
    0.9989578128f, 0.9990214109f, 0.9990811348f, 0.9991372228f,
    0.9991898537f, 0.9992392659f, 0.9992856979f, 0.9993293285f,
};

static constexpr int   TANH_LUT_N        = 128;
static constexpr float TANH_LUT_MAX      = 4.0f;
static constexpr float TANH_LUT_STEP_INV = 31.75f;
static constexpr float TANH_LUT_CLAMP    = 0.9993293285f;

static inline float tanh_ilut(float x) noexcept
{
    const float ax   = x < 0.0f ? -x : x;
    const float idxf = ax * TANH_LUT_STEP_INV;
    const int   idx  = static_cast<int>(idxf);
    if (idx >= TANH_LUT_N - 1)
        return x < 0.0f ? -TANH_LUT_CLAMP : TANH_LUT_CLAMP;
    const float frac = idxf - static_cast<float>(idx);
    const float v    = tanh_lut_tbl[idx] + frac * (tanh_lut_tbl[idx + 1] - tanh_lut_tbl[idx]);
    return x < 0.0f ? -v : v;
}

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

            const float tanh_x0 = tanh_ilut(x0 * INV_TWO_VT);
            const float s0 = delay_[0] + tune_ * (tanh_x0 - stage_tanh_[0]);
            delay_[0] = s0;
            stage_tanh_[0] = tanh_ilut(s0 * INV_TWO_VT);

            for (int k = 1; k <= 2; ++k) {
                const float sk = delay_[k] + tune_ * (stage_tanh_[k - 1] - stage_tanh_[k]);
                delay_[k] = sk;
                stage_tanh_[k] = tanh_ilut(sk * INV_TWO_VT);
            }

            const float s3 =
                delay_[3] + tune_ * (stage_tanh_[2] - tanh_ilut(delay_[3] * INV_TWO_VT));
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

}  // namespace huovilainen2004_lut
