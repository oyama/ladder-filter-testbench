// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
// D'Angelo 2014 non-linear Moog ladder filter — tanh_ilut variant.
//
// Ablation study: identical algorithm and structure to dangelo2014, but
// std::tanh replaced by a 128-entry LUT + linear interpolation (same LUT
// as darsana2026).  Isolates the tanh cost from oversampling effects.
//
// Expected result on RP2350 (Cortex-M33):
//   std::tanh  ≈  80–90 cy/call × 5 calls = ~425 cy overhead
//   tanh_ilut  ≈  12   cy/call × 5 calls =  ~60 cy overhead
//   Remaining cost difference vs darsana2026 = 2× OVS structure.

#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>

namespace dangelo2014_lut {

// 128-entry LUT for tanh(x) over [−4, +4]; max interpolation error 9.5e-5.
// Placed in .data (SRAM) on ARM targets for deterministic single-cycle access.
// 'static' is intentional: one TU uses this header so no ODR concern arises.
// Force the LUT into SRAM on ARM ELF targets (e.g. RP2350) for deterministic
// access latency.  Excluded on Apple/Darwin (Mach-O) because its section syntax
// differs; on those hosts the table lands in .rodata/.const, which is fine for
// host-side quality tests.
#if (defined(__arm__) || defined(__aarch64__)) && !defined(__APPLE__)
#  define DANGELO_LUT_ATTR __attribute__((section(".data")))
#else
#  define DANGELO_LUT_ATTR
#endif

static DANGELO_LUT_ATTR float tanh_lut_tbl[128] = {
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
static constexpr float TANH_LUT_STEP_INV = 31.75f;   // (N-1) / MAX = 127 / 4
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
    static constexpr unsigned FILTER_ORDER = 4;
    static constexpr float THERMAL_VOLTAGE = 26.0e-3f;
    static constexpr float MAX_RESONANCE_K = 4.5f;

    explicit LadderFilter(float sampling_rate) : sampling_rate_(sampling_rate) {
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
        float y_nl = tanh_ilut(k0g_ * (x + s_feedback_[0]));

        for (unsigned stage = 0; stage < FILTER_ORDER; ++stage) {
            const float y_in = y_nl;
            const float y_delta = k0s_ * (y_in + s_stage_[stage]);

            y_out = y_delta + s_integrator_[stage];
            y_nl = tanh_ilut(vt2_inv_ * y_out);

            s_integrator_[stage] = y_delta + y_out;
            s_stage_[stage] = r1s_ * y_in - q0s_ * y_nl;
        }

        const float output = -y_out;
        const float feedback = resonance_k_ * y_out;

        for (unsigned stage = 0; stage < FILTER_ORDER - 1; ++stage) {
            s_feedback_[stage] =
                r_feedback_[stage] * x + q_feedback_[stage] * feedback + s_feedback_[stage + 1];
        }

        s_feedback_[FILTER_ORDER - 1] =
            r_feedback_[FILTER_ORDER - 1] * x + q_feedback_[FILTER_ORDER - 1] * feedback;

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
            const float qg = rg - BINOMIAL[stage - 1] * std::pow(base, static_cast<float>(stage));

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

}  // namespace dangelo2014_lut
