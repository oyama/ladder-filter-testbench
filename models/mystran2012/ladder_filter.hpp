// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
// mystran (Teemu Voipio) non-linear zero-delay ladder filter.
//
// Source:
//   Teemu Voipio (mystran), "Cheap non-linear zero-delay filters",
//   KVR Audio forum, 2012.
//   https://www.kvraudio.com/forum/viewtopic.php?t=349859
//
// Modifications for this testbench:
//   - Wrapped in namespace mystran2012
//   - Added set_cutoff() / set_resonance() / clear() interface
//   - Applies analog-domain 2*Vt scaling at the wrapper I/O so the saturator
//     operates at the same level as the SPICE reference
//   - DSP core (process, tanhXdX) is otherwise unchanged from the original
//
//// LICENSE TERMS: Copyright 2012 Teemu Voipio
//
// You can use this however you like for pretty much any purpose,
// as long as you don't claim you wrote it. There is no warranty.
//
// Distribution of substantial portions of this code in source form
// must include this copyright notice and list of conditions.
//
#pragma once

#include <cmath>
#include <numbers>

namespace mystran2012 {

class LadderFilter {
   public:
    static constexpr double VT = 0.026;
    static constexpr double TWO_VT = 2.0 * VT;
    static constexpr double INV_TWO_VT = 1.0 / TWO_VT;

    static constexpr float MAX_RESONANCE_K = 4.5f;

    explicit LadderFilter(float sampling_rate) : sampling_rate_(sampling_rate) {
        clear();
        set_cutoff(1000.0f);
        set_resonance(0.0f);
    }

    void clear() {
        f = 0.0;
        r = 0.0;
        zi = 0.0;
        s[0] = s[1] = s[2] = s[3] = 0.0;
    }

    void set_cutoff(float cutoff_hz) {
        f = tan(std::numbers::pi * cutoff_hz / sampling_rate_);
    }

    void set_resonance(float resonance_k) {
        r = resonance_k;  // original `r = (40.0/9.0) * resonance;`
    }

    float process(float x) {
        // Normalize the signal into the transistor pair's 2*Vt domain so the
        // saturator operates at the same level as the SPICE reference.
        x *= INV_TWO_VT;

        // input with half delay, for non-linearities
        double ih = 0.5 * (x + zi);
        zi = x;

        // evaluate the non-linear gains
        double t0 = tanhXdX(ih - r * s[3]);
        double t1 = tanhXdX(s[0]);
        double t2 = tanhXdX(s[1]);
        double t3 = tanhXdX(s[2]);
        double t4 = tanhXdX(s[3]);

        // g# the denominators for solutions of individual stages
        double g0 = 1 / (1 + f * t1), g1 = 1 / (1 + f * t2);
        double g2 = 1 / (1 + f * t3), g3 = 1 / (1 + f * t4);

        // f# are just factored out of the feedback solution
        double f3 = f * t3 * g3, f2 = f * t2 * g2 * f3, f1 = f * t1 * g1 * f2,
               f0 = f * t0 * g0 * f1;

        // solve feedback
        double y3 =
            (g3 * s[3] + f3 * g2 * s[2] + f2 * g1 * s[1] + f1 * g0 * s[0] + f0 * x) / (1 + r * f0);

        // then solve the remaining outputs (with the non-linear gains here)
        double xx = t0 * (x - r * y3);
        double y0 = t1 * g0 * (s[0] + f * xx);
        double y1 = t2 * g1 * (s[1] + f * y0);
        double y2 = t3 * g2 * (s[2] + f * y1);

        // update state
        s[0] += 2 * f * (xx - y0);
        s[1] += 2 * f * (y0 - y1);
        s[2] += 2 * f * (y1 - y2);
        s[3] += 2 * f * (y2 - t4 * y3);

        // Restore the output back to the external signal domain after running
        // the ladder internally at the SPICE-matched saturation level.
        return static_cast<float>(y3 * TWO_VT);
    }

   private:
    float sampling_rate_;

    double f;
    double r;
    // input delay and state
    double zi;
    double s[4] = {0, 0, 0, 0};

    // tanh(x)/x approximation, flatline at very high inputs
    // so might not be safe for very large feedback gains
    // [limit is 1/15 so very large means ~15 or +23dB]
    double tanhXdX(double x) {
        double a = x * x;
        // IIRC I got this as Pade-approx for tanh(sqrt(x))/sqrt(x)
        return ((a + 105) * a + 945) / ((15 * a + 420) * a + 945);
    }
};
}  // namespace mystran2012
