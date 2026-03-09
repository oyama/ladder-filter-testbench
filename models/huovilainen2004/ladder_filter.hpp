// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#pragma once

// Huovilainen (2004) non-linear Moog ladder filter.
//
// Reference:
//   A. Huovilainen, "Non-linear digital implementation of the Moog ladder
//   filter," Proc. Int. Conf. Digital Audio Effects (DAFx-04), Naples, 2004.
//
// Provenance:
//   This is an independent C++ implementation derived solely from the
//   equations and pseudocode published in the DAFx-04 paper.  No existing
//   C++ or MATLAB source code was copied or transliterated.
//
//   The fcr/acr correction polynomials (Table 1 of the paper) and the
//   half-sample phase-compensation scheme (Section 4) are reproduced
//   directly from the paper.  The widely-circulated CSound port by
//   Victor Lazzarini (LGPLv2.1) and the ddiakopoulos/MoogLadders
//   collection (Unlicense) were consulted only to cross-check the
//   polynomial coefficients; no code from either source appears here.
//
// Key design decisions vs. common CSound-derived ports:
//   - Signal scale matches the SPICE BJT reference: voltages in volts,
//     VT = 26 mV (actual thermal voltage at room temperature).
//     Common ports use thermal = 0.000025, which places saturation at
//     ~40 V and renders the non-linearity effectively inactive at normal
//     audio signal levels.
//   - Cutoff coefficient fc is normalised at the input sample rate fs
//     (as in the original MATLAB), not at the 2×fs oversampled rate.
//     The internal 2× loop halves the effective step size, producing the
//     correct pole location without an additional factor.
//   - Double precision throughout for numerical stability at high
//     sampling rates (up to 768 kHz in this testbench).
//   - res_quad = resonance_k × acr  (k ∈ [0, 4], ~4 = self-oscillation).

#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>

namespace huovilainen2004 {

class LadderFilter {
public:
    // BJT thermal voltage — identical to SPICE reference (.param VT=0.026)
    static constexpr double VT             = 0.026;
    static constexpr double TWO_VT         = 2.0 * VT;
    static constexpr double INV_TWO_VT     = 1.0 / TWO_VT;
    static constexpr int    OVERSAMPLE     = 2;
    static constexpr float  MAX_RESONANCE_K = 4.5f;

    explicit LadderFilter(float sampling_rate)
        : sampling_rate_(sampling_rate) {
        clear();
        set_cutoff(1000.0f);
        set_resonance(0.0f);
    }

    void clear() {
        delay_.fill(0.0);
        stage_tanh_.fill(0.0);
        delay_4_ = 0.0;
        delay_5_ = 0.0;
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
        const double input = static_cast<double>(x);

        for (int j = 0; j < OVERSAMPLE; ++j) {
            // Resonance feedback from half-sample-delayed output
            const double x0 = input - res_quad_ * delay_5_;

            // Stage 0: input nonlinearity + integrator
            const double tanh_x0 = std::tanh(x0 * INV_TWO_VT);
            const double s0      = delay_[0] + tune_ * (tanh_x0 - stage_tanh_[0]);
            delay_[0]      = s0;
            stage_tanh_[0] = std::tanh(s0 * INV_TWO_VT);

            // Stages 1–2: cascade
            for (int k = 1; k <= 2; ++k) {
                const double sk  = delay_[k] + tune_ * (stage_tanh_[k - 1] - stage_tanh_[k]);
                delay_[k]      = sk;
                stage_tanh_[k] = std::tanh(sk * INV_TWO_VT);
            }

            // Stage 3: tanh on previous state, not updated into stage_tanh_
            const double s3 = delay_[3]
                + tune_ * (stage_tanh_[2] - std::tanh(delay_[3] * INV_TWO_VT));
            delay_[3] = s3;

            // 0.5-sample delay for phase compensation (Huovilainen 2004, Sec. 4)
            delay_5_ = (s3 + delay_4_) * 0.5;
            delay_4_ = s3;
        }

        return static_cast<float>(delay_5_);
    }

private:
    void update_coefficients() {
        // Normalized cutoff at the input sample rate (original Huovilainen 2004
        // MATLAB formulation). The 2× internal oversampling loop in process()
        // halves the effective step size, so coefficients are computed at fs,
        // not 2×fs.
        const double fc  = static_cast<double>(cutoff_hz_)
                         / static_cast<double>(sampling_rate_);
        // Huovilainen uses f = fc/2 in the pole formula
        const double f   = fc * 0.5;
        const double fc2 = fc * fc;
        const double fc3 = fc2 * fc;

        // Frequency-correction polynomial (Huovilainen 2004, Table 1)
        const double fcr = 1.8730 * fc3 + 0.4955 * fc2 - 0.6490 * fc + 0.9988;

        // Resonance-correction polynomial (ibid.)
        const double acr = -3.9364 * fc2 + 1.8409 * fc + 0.9968;

        // Integrator gain, scaled to BJT voltage units so that
        //   stage_update = delay + tune * (tanh(x/(2VT)) - tanh(delay/(2VT)))
        // reproduces a first-order IIR with pole at exp(-2π f fcr) in the
        // small-signal limit.
        tune_ = (1.0 - std::exp(-2.0 * std::numbers::pi * f * fcr)) * TWO_VT;

        // Feedback amplitude with frequency-dependent resonance correction.
        // resonance_k ∈ [0, 4]:  ~4 → self-oscillation boundary.
        res_quad_ = static_cast<double>(resonance_k_) * acr;
    }

    float sampling_rate_;
    float cutoff_hz_    = 1000.0f;
    float resonance_k_  = 0.0f;

    double tune_     = 0.0;
    double res_quad_ = 0.0;

    // delay_[0..3]: capacitor voltages for the 4 stages
    // stage_tanh_[0..2]: cached tanh(delay_[k] / 2VT) for k=0,1,2
    // delay_4_: stage[3] from the previous oversample step
    // delay_5_: half-sample-delayed output
    std::array<double, 4> delay_{};
    std::array<double, 3> stage_tanh_{};
    double delay_4_ = 0.0;
    double delay_5_ = 0.0;
};

}  // namespace huovilainen2004
