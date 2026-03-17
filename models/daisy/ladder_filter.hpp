// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
//
// DaisySP LadderFilter — testbench wrapper.
//
// Provenance:
//   Wraps daisysp::LadderFilter from the DaisySP library by Infrasonic Audio
//   LLC / Electro-Smith (BSD-3-Clause, 2024). Algorithm: Huovilainen New Moog
//   (HNM) as per CMJ Jun 2006, originally by Richard van Hoesel v1.03 (2021).
//   The DSP core is unmodified.
//   https://github.com/electro-smith/DaisySP
//
// Resonance mapping:
//   daisysp::LadderFilter::SetRes(res) maps res→K via K = 4*res (max res=1.8).
//   We pass res = k / 4.0 so that the internal K equals the testbench k value,
//   matching the convention of all other models (self-oscillation near k ≈ 4).
//
// Passband gain:
//   Init() defaults to pbg = 0.5, which adds an input feedforward boost.
//   SetPassbandGain(0.0) disables this so the gain at DC equals unity.
//
// Input drive:
//   Init() defaults to drive = 0.5, which scales the input by 0.5 before the
//   tanh stage.  SetInputDrive(1.0) restores unity-gain input behaviour.

#pragma once

#include <algorithm>

#include "ladder.h"   // daisysp::LadderFilter (DaisySP/Source/Filters/)

namespace daisy {

class LadderFilter {
public:
    static constexpr float MAX_RESONANCE_K = 4.5f;
    static constexpr float VT              = 0.026f;
    static constexpr float TWO_VT          = 2.0f * VT;
    static constexpr float INV_TWO_VT      = 1.0f / TWO_VT;

    explicit LadderFilter(float sampling_rate) : sampling_rate_(sampling_rate) {
        init();
    }

    void clear() {
        init();
    }

    void set_cutoff(float hz) {
        filter_.SetFreq(hz);
    }

    void set_resonance(float k) {
        k = std::clamp(k, 0.0f, MAX_RESONANCE_K);
        filter_.SetRes(k / 4.0f);
    }

    float process(float x) {
        // Normalize into the transistor pair's 2*Vt domain so DaisySP's
        // nonlinearity operates at the same level as the SPICE reference.
        return filter_.Process(x * INV_TWO_VT) * TWO_VT;
    }

private:
    void init() {
        filter_.Init(sampling_rate_);
        filter_.SetPassbandGain(0.0f);
        filter_.SetInputDrive(1.0f);
    }

    float                  sampling_rate_;
    daisysp::LadderFilter  filter_;
};

}  // namespace daisy
