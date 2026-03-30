// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
//
// Pure Data bob~ — testbench wrapper.
//
// Provenance:
//   Wraps bob~ from the Pure Data source tree by Miller Puckette
//   (BSD 3-Clause, 2015).  Algorithm: 4th-order Runge-Kutta integration of
//   the continuous-time Moog ladder ODE.  The DSP core is unmodified.
//   https://github.com/pure-data/pure-data  (pinned: tag 0.56-2)
//
// Platform adaptation:
//   bob~.c is a Pd external and references Pd runtime functions that are
//   never called in this testbench.  stub/pd_stub.c provides no-op
//   definitions so the translation unit links cleanly.  bob_interface.c
//   brings in bob~.c via #include to access its static helper functions
//   directly; bob_tilde_setup is renamed to bob_tilde_setup_unused_.
//
// Nonlinearity:
//   clip(v, sat) = sat · (u − u³/3),  u = clamp(v/sat, −1, 1)
//   A cubic approximation to sat·tanh(v/sat).  The output is bounded at
//   ±2/3·sat (reached when |v| = sat), whereas tanh continues to rise
//   smoothly past that point.  At |v| = sat (= TWO_VT = 0.052 V), the
//   cubic output is ≈ 87 % of the tanh output; at |v| = 2·sat it is ≈ 69 %.
//   Inputs above |sat| are hard-clamped to the cubic maximum.
//   Internal arithmetic is double-precision.
//
// Saturation:
//   bob~'s Pd default is saturation = 3.0, tuned for audio-range signals.
//   This wrapper sets saturation = TWO_VT = 0.052 so the nonlinear knee
//   aligns with the SPICE reference domain (signals ≈ ±2·VT = ±0.052 V),
//   matching the operating point of the other five-stage models without
//   rescaling the I/O path.
//   Because the cubic clips harder than tanh, nonlinear behaviour diverges
//   from tanh-based models for amplitudes above ~0.052 V (1 × 2VT).
//
// Resonance mapping:
//   bob~'s resonance is the direct feedback coefficient k in x − k·s₄.
//   No mapping is applied; self-oscillation onset is at k ≈ 4 by construction,
//   matching the testbench convention.
//
// Oversampling:
//   Two Runge-Kutta sub-steps per audio sample (bob~ default).

#pragma once

#include <algorithm>
#include "bob_interface.h"

namespace puredata_model {

class LadderFilter {
    static constexpr float VT             = 0.026f;
    static constexpr float TWO_VT         = 0.052f;
    static constexpr float MAX_RESONANCE_K = 4.5f;

    bob_handle_t h_;

public:
    explicit LadderFilter(float sampling_rate)
        : h_(bob_create(sampling_rate, TWO_VT, 2)) {}

    ~LadderFilter() { bob_destroy(h_); }

    /* Non-copyable (owns the handle). */
    LadderFilter(const LadderFilter &) = delete;
    LadderFilter &operator=(const LadderFilter &) = delete;

    void  clear()               { bob_reset(h_); }
    void  set_cutoff(float hz)  { bob_set_cutoff(h_, hz); }
    void  set_resonance(float k){
        bob_set_resonance(h_, std::clamp(k, 0.f, MAX_RESONANCE_K));
    }
    float process(float x)      { return bob_process(h_, x); }
};

} // namespace puredata_model
