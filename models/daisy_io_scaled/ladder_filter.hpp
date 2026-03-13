// Variant of models/daisy/ladder_filter.hpp for comparison.
// This version keeps input/output scaling changes separated as an explicit
// model variant.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#pragma once

#include <algorithm>

#include "ladder.h"   // daisysp::LadderFilter (DaisySP/Source/Filters/)

namespace daisy_io_scaled {

class LadderFilter {
public:
    static constexpr float MAX_RESONANCE_K = 4.5f;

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
        return filter_.Process(x * inv_two_vt_) * two_vt_;
    }

private:
    void init() {
        filter_.Init(sampling_rate_);
        filter_.SetPassbandGain(0.0f);
        filter_.SetInputDrive(1.0f);
    }

    float                           sampling_rate_;
    daisysp::LadderFilter           filter_;
    static constexpr float          vt_         = 0.026f;
    static constexpr float          two_vt_     = 2.0f * vt_;
    static constexpr float          inv_two_vt_ = 1.0f / two_vt_;
};

}  // namespace daisy_io_scaled
