// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#pragma once

// Zavalishin (2012) nonlinear TPT/ZDF transistor-cascade ladder filter.
//
// Reference:
//   V. Zavalishin, "The Art of VA Filter Design", rev. 2.1.2, 2020.
//   PDF: https://www.native-instruments.com/fileadmin/ni_media/downloads/pdf/VAFilterDesign_2.1.2.pdf
//   - Chapter 5, §5.1 "Analog model": Fig. 5.1 introduces the linear
//     transistor 4-pole ladder.
//   - Chapter 5, §5.3 "Digital model": equation (5.8) gives the linear TPT/ZDF
//     solve for the feedback input u of the 4-pole ladder.
//   - Chapter 6, §6.5 "Iterative methods": discusses iterative solution of
//     nonlinear ZDF equations and explicitly notes that iteration count should
//     be bounded in realtime use.
//   - Chapter 6, §6.9 "Saturation in 1-pole filters", especially:
//       * equation (6.25): nonlinear transistor-ladder 1-pole
//       * Figures 6.30-6.33: nonlinear 1-pole, cascaded/optimized cascade,
//         and the full nonlinear transistor ladder
//       * the continuous-time nonlinear ladder equations printed immediately
//         below Figure 6.33
//   - Chapter 3, §§3.6-3.9: trapezoidal integration / bilinear transform /
//     zero-delay feedback, used here to derive the implicit per-sample solve.
//
// Provenance:
//   This is an original C++ implementation written from the equations in
//   the book, not a copy of an upstream codebase. Relative to the book's
//   presentation, this implementation makes the following integration choices:
//   - The book writes the transistor nonlinearity as plain tanh(v). Here it is
//     implemented as sat(v) = 2·VT·tanh(v / 2·VT) with VT = 0.026 V, so the
//     saturator matches the voltage scale of the repository's SPICE reference
//     circuit (.param VT=0.026).
//   - The continuous-time equations printed below Fig. 6.33 are discretized
//     with TPT / trapezoidal integration, producing an implicit 5-unknown
//     nonlinear system per sample: feedback input u plus stage outputs y0..y3.
//   - That nonlinear system is solved by Newton-Raphson with backtracking line
//     search. This is an implementation choice for robust real-time solving;
//     the book discusses iterative solution strategies in §6.5 but does not
//     prescribe this exact solver structure for Fig. 6.33.
//   - Failure modes are handled explicitly rather than hidden:
//       * if line search finds no residual-reducing step, that Newton update
//         is skipped for the current iteration (alpha = 0)
//       * if Newton reaches MAX_NR_ITER without convergence, the previous
//         sample's output/state are held for that sample
//       * if Newton produces a non-finite iterate, all state is cleared and
//         the current output is forced to 0
//
//   The nonlinear ZDF system (5 unknowns: u, y0..y3) is solved per sample
//   by Newton-Raphson with backtracking line search. The Jacobian of the
//   F1..F4 sub-system is lower bidiagonal, enabling an O(N) forward
//   substitution; δu is then resolved from F0 which couples u and y3
//   through the feedback gain r.
//   The previous sample's solution is reused as the initial guess (warm
//   start). After the TPT state update s_n = 2·y_n − s_{n-1}, the warm-
//   start point does NOT generally satisfy F1..F4 for the new sample:
//   F_k evaluates to −2·f·(sat(y_{k-1,n}) − sat(y_{k,n})), which is
//   proportional to f and can be large near the Nyquist limit.
//   The backtracking line search guards against step overshoot in this
//   regime; it rarely triggers for fc < fs/4 in practice.
//
// Residuals (§6.9, bilinear discretisation):
//   F0: u  − x + r·y3                          = 0
//   F1: y0 − s0 − f·(sat(u)  − sat(y0))        = 0
//   F2: y1 − s1 − f·(sat(y0) − sat(y1))        = 0
//   F3: y2 − s2 − f·(sat(y1) − sat(y2))        = 0
//   F4: y3 − s3 − f·(sat(y2) − sat(y3))        = 0

#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>

namespace zavalishin2012 {

class LadderFilter {
public:
    static constexpr double VT              = 0.026;        // BJT thermal voltage (matches SPICE .param VT=0.026)
    static constexpr double TWO_VT          = 2.0 * VT;    // saturation amplitude: sat(v) saturates at ±2VT
    static constexpr double INV_TWO_VT      = 1.0 / TWO_VT;// tanh argument scale: tanh(v · INV_TWO_VT) = tanh(v/2VT)
    static constexpr float  MAX_RESONANCE_K = 4.5f;        // upper clamp used across the testbench; self-oscillation onset is near 4.0
    static constexpr int    MAX_NR_ITER     = 24;           // practical cap: enough for the high-f / high-resonance cases exercised here without unbounded per-sample work
    static constexpr double NR_TOL          = 1.0e-12;     // strict residual target in double precision; chosen to keep NR truncation well below audible/model-comparison error

    explicit LadderFilter(float sampling_rate)
        : sampling_rate_(sampling_rate) {
        clear();
        set_cutoff(1000.0f);
        set_resonance(0.0f);
    }

    void clear() {
        s_.fill(0.0);
        u_prev_ = 0.0;
        y_prev_.fill(0.0);
    }

    void set_cutoff(float cutoff_hz) {
        cutoff_hz_ = std::clamp(cutoff_hz, 0.0f, sampling_rate_ * 0.499f);
        update_coefficients();
    }

    void set_resonance(float resonance_k) {
        resonance_k_ = std::clamp(resonance_k, 0.0f, MAX_RESONANCE_K);
        update_coefficients();
    }

    float process(float x_in) {
        const double x = static_cast<double>(x_in);

        // Warm start: the previous sample's solution is a good initial guess
        // but does not generally satisfy F1..F4 (residuals are O(f·Δv)).
        double u  = u_prev_;
        double y0 = y_prev_[0];
        double y1 = y_prev_[1];
        double y2 = y_prev_[2];
        double y3 = y_prev_[3];

        bool converged = false;
        for (int iter = 0; iter < MAX_NR_ITER; ++iter) {
            // t = tanh(v/2VT); sat(v) = TWO_VT·t; sat'(v) = 1 − t²
            const double tu = std::tanh(u  * INV_TWO_VT);
            const double t0 = std::tanh(y0 * INV_TWO_VT);
            const double t1 = std::tanh(y1 * INV_TWO_VT);
            const double t2 = std::tanh(y2 * INV_TWO_VT);
            const double t3 = std::tanh(y3 * INV_TWO_VT);

            const double spu = 1.0 - tu * tu;
            const double sp0 = 1.0 - t0 * t0;
            const double sp1 = 1.0 - t1 * t1;
            const double sp2 = 1.0 - t2 * t2;
            const double sp3 = 1.0 - t3 * t3;

            // Residual vector F(u, y0..y3) = 0 for the TPT-discretized ladder:
            //   F0 = u  - x + r·y3
            //   F1 = y0 - s0 - f·(sat(u)  - sat(y0))
            //   F2 = y1 - s1 - f·(sat(y0) - sat(y1))
            //   F3 = y2 - s2 - f·(sat(y1) - sat(y2))
            //   F4 = y3 - s3 - f·(sat(y2) - sat(y3))
            // with f·sat(v) = fv_·tanh(v/2VT), where fv_ = f·TWO_VT.
            const double res0 = u  - x + r_ * y3;
            const double res1 = y0 - s_[0] - fv_ * (tu - t0);
            const double res2 = y1 - s_[1] - fv_ * (t0 - t1);
            const double res3 = y2 - s_[2] - fv_ * (t1 - t2);
            const double res4 = y3 - s_[3] - fv_ * (t2 - t3);

            if (std::max({std::abs(res0), std::abs(res1), std::abs(res2),
                          std::abs(res3), std::abs(res4)}) < NR_TOL) {
                converged = true;
                break;
            }

            // Jacobian of [F1 F2 F3 F4]^T with respect to [y0 y1 y2 y3]^T:
            //   b1 = dF1/dy0 = 1 + f·sat'(y0),  c2 = dF2/dy0 = -f·sat'(y0)
            //   b2 = dF2/dy1 = 1 + f·sat'(y1),  c3 = dF3/dy1 = -f·sat'(y1)
            //   b3 = dF3/dy2 = 1 + f·sat'(y2),  c4 = dF4/dy2 = -f·sat'(y2)
            //   b4 = dF4/dy3 = 1 + f·sat'(y3)
            //   a1 = dF1/du  = -f·sat'(u)
            const double b1 = 1.0 + f_ * sp0;
            const double c2 = -f_ * sp0;
            const double b2 = 1.0 + f_ * sp1;
            const double c3 = -f_ * sp1;
            const double b3 = 1.0 + f_ * sp2;
            const double c4 = -f_ * sp2;
            const double b4 = 1.0 + f_ * sp3;
            const double a1 = -f_ * spu;

            // Forward substitution in affine form:
            //   δy_i = p_i + q_i·δu
            const double ib1 = 1.0 / b1;
            const double p1  = -res1 * ib1;
            const double q1  = -a1 * ib1;
            const double ib2 = 1.0 / b2;
            const double p2  = (-res2 - c2 * p1) * ib2;
            const double q2  = (-c2 * q1) * ib2;
            const double ib3 = 1.0 / b3;
            const double p3  = (-res3 - c3 * p2) * ib3;
            const double q3  = (-c3 * q2) * ib3;
            const double ib4 = 1.0 / b4;
            const double p4  = (-res4 - c4 * p3) * ib4;
            const double q4  = (-c4 * q3) * ib4;

            // Linearized F0:
            //   res0 + δu + r·δy3 = res0 + δu + r·(p4 + q4·δu) = 0
            const double du  = (-res0 - r_ * p4) / (1.0 + r_ * q4);
            const double dy0 = p1 + q1 * du;
            const double dy1 = p2 + q2 * du;
            const double dy2 = p3 + q3 * du;
            const double dy3 = p4 + q4 * du;

            const double res_max = std::max({std::abs(res0), std::abs(res1),
                                             std::abs(res2), std::abs(res3), std::abs(res4)});
            const double alpha = backtrack(x, u, y0, y1, y2, y3,
                                           du, dy0, dy1, dy2, dy3, res_max);
            u  += alpha * du;
            y0 += alpha * dy0;
            y1 += alpha * dy1;
            y2 += alpha * dy2;
            y3 += alpha * dy3;
        }

        // Safety guards before writing back state.
        // Non-finite: hard reset plus forced-zero output.
        if (!std::isfinite(u)  || !std::isfinite(y0) || !std::isfinite(y1) ||
            !std::isfinite(y2) || !std::isfinite(y3)) {
            clear();
            return 0.0f;
        }
        // Not converged within MAX_NR_ITER: keep previous state and output
        // rather than committing an unreliable solution into the integrators.
        if (!converged)
            return static_cast<float>(y_prev_[3]);

        // TPT integrator state update: s_{n} = 2·y_{n} − s_{n-1}
        s_[0] = 2.0 * y0 - s_[0];
        s_[1] = 2.0 * y1 - s_[1];
        s_[2] = 2.0 * y2 - s_[2];
        s_[3] = 2.0 * y3 - s_[3];

        u_prev_    = u;
        y_prev_[0] = y0;
        y_prev_[1] = y1;
        y_prev_[2] = y2;
        y_prev_[3] = y3;

        return static_cast<float>(y3);
    }

private:
    // Backtracking line search: halve the Newton step until the max residual
    // strictly decreases. Needed when the warm-start residuals are large
    // (f = tan(π·fc/fs) >> 1, i.e. fc > fs/4), where a full Newton step
    // can overshoot. Returns alpha in (0, 1] if an improving step is found,
    // or 0.0 if none of the 8 candidates reduces the residual. The caller
    // treats alpha = 0 as an explicit "skip this Newton update" condition.
    double backtrack(double x,
                     double u,  double y0, double y1, double y2, double y3,
                     double du, double dy0, double dy1, double dy2, double dy3,
                     double res_max) const {
        double alpha = 1.0;
        for (int ls = 0; ls < 8; ++ls) {
            const double u_t  = u  + alpha * du;
            const double y0_t = y0 + alpha * dy0;
            const double y1_t = y1 + alpha * dy1;
            const double y2_t = y2 + alpha * dy2;
            const double y3_t = y3 + alpha * dy3;
            const double tu_t = std::tanh(u_t  * INV_TWO_VT);
            const double t0_t = std::tanh(y0_t * INV_TWO_VT);
            const double t1_t = std::tanh(y1_t * INV_TWO_VT);
            const double t2_t = std::tanh(y2_t * INV_TWO_VT);
            const double t3_t = std::tanh(y3_t * INV_TWO_VT);
            const double nr0  = u_t  - x + r_ * y3_t;
            const double nr1  = y0_t - s_[0] - fv_ * (tu_t - t0_t);
            const double nr2  = y1_t - s_[1] - fv_ * (t0_t - t1_t);
            const double nr3  = y2_t - s_[2] - fv_ * (t1_t - t2_t);
            const double nr4  = y3_t - s_[3] - fv_ * (t2_t - t3_t);
            if (std::max({std::abs(nr0), std::abs(nr1), std::abs(nr2),
                          std::abs(nr3), std::abs(nr4)}) < res_max)
                return alpha;
            alpha *= 0.5;
        }
        return 0.0;  // no improving step found: caller skips this update
    }

    void update_coefficients() {
        f_  = std::tan(std::numbers::pi * static_cast<double>(cutoff_hz_)
                       / static_cast<double>(sampling_rate_));
        r_  = static_cast<double>(resonance_k_);
        fv_ = f_ * TWO_VT;
    }

    float sampling_rate_ = 48000.0f;
    float cutoff_hz_     = 1000.0f;
    float resonance_k_   = 0.0f;

    double f_  = 0.0;  // bilinear integrator coefficient: tan(π·fc/fs)
    double r_  = 0.0;  // feedback gain (= resonance_k)
    double fv_ = 0.0;  // f·TWO_VT: allows f·sat(v) = fv_·tanh(v/2VT)

    std::array<double, 4> s_{};       // TPT integrator states
    double u_prev_ = 0.0;             // previous NR solution, cached for warm start
    std::array<double, 4> y_prev_{};  // previous NR solution, cached for warm start
};

}  // namespace zavalishin2012
