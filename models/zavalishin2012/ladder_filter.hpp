// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#pragma once

// Zavalishin (2012) nonlinear TPT/ZDF transistor-cascade ladder filter.
//
// Reference:
//   V. Zavalishin, "The Art of VA Filter Design", rev. 2.1.2, 2020.
//   §6.9 Transistor-cascade ladder (Fig. 6.31–6.33).
//
// Provenance:
//   This is an original C++ implementation written from the equations in
//   the book. Each integrator stage is driven by sat(y_{n-1}) − sat(y_n),
//   where y_{-1} = u (filter input after feedback subtraction), and
//   sat(v) = 2·VT·tanh(v / 2·VT) is the BJT saturation function with
//   thermal voltage VT = 0.026 V, matching the SPICE reference circuit
//   (.param VT=0.026). The book presents the model with plain tanh(v);
//   the 2·VT scaling is applied here to match the physical voltage levels
//   of the SPICE circuit.
//
//   The nonlinear ZDF system (5 unknowns: u, y0..y3) is solved per sample
//   by Newton-Raphson. The Jacobian of the F1..F4 sub-system is lower
//   bidiagonal, enabling an O(N) forward substitution; δu is then resolved
//   from F0 which couples u and y3 through the feedback gain r.
//   The previous sample's solution is reused as the initial guess (warm
//   start). After the TPT state update s_n = 2·y_n − s_{n-1}, the warm-
//   start point does NOT generally satisfy F1..F4 for the new sample:
//   F_k evaluates to −2·f·(sat(y_{k-1,n}) − sat(y_{k,n})), which is
//   proportional to f and can be large near the Nyquist limit.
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
    static constexpr float  MAX_RESONANCE_K = 4.5f;        // upper clamp; self-oscillation onset near 4.0
    static constexpr int    MAX_NR_ITER     = 24;           // NR iteration cap; iteration count grows with f = tan(π·fc/fs)
    static constexpr double NR_TOL          = 1.0e-12;     // per-residual convergence threshold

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
        cutoff_hz_ = std::clamp(cutoff_hz, 1.0f, sampling_rate_ * 0.499f);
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

        for (int iter = 0; iter < MAX_NR_ITER; ++iter) {
            // t = tanh(v/2VT);  sat(v) = TWO_VT·t;  sat'(v) = 1 − t²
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

            // f·sat(v) = fv_·t  (fv_ = f·TWO_VT, precomputed in update_coefficients)
            const double res0 = u  - x + r_ * y3;
            const double res1 = y0 - s_[0] - fv_ * (tu - t0);
            const double res2 = y1 - s_[1] - fv_ * (t0 - t1);
            const double res3 = y2 - s_[2] - fv_ * (t1 - t2);
            const double res4 = y3 - s_[3] - fv_ * (t2 - t3);

            if (std::max({std::abs(res0), std::abs(res1), std::abs(res2),
                          std::abs(res3), std::abs(res4)}) < NR_TOL)
                break;

            // F1..F4 sub-system Jacobian: diagonal b_i = 1 + f·sp_{i-1},
            // sub-diagonal c_{i+1} = −f·sp_{i-1} = 1 − b_i
            const double b1 = 1.0 + f_ * sp0,  c2 = 1.0 - b1;
            const double b2 = 1.0 + f_ * sp1,  c3 = 1.0 - b2;
            const double b3 = 1.0 + f_ * sp2,  c4 = 1.0 - b3;
            const double b4 = 1.0 + f_ * sp3;
            const double a1 = -f_ * spu;  // ∂F1/∂u: coupling from u into stage 1

            // Forward substitution: δy_N = p_N + q_N·δu
            const double ib1=1.0/b1, p1=-res1*ib1,             q1=-a1*ib1;
            const double ib2=1.0/b2, p2=(-res2-c2*p1)*ib2,     q2=(-c2*q1)*ib2;
            const double ib3=1.0/b3, p3=(-res3-c3*p2)*ib3,     q3=(-c3*q2)*ib3;
            const double ib4=1.0/b4, p4=(-res4-c4*p3)*ib4,     q4=(-c4*q3)*ib4;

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
    // Backtracking line search: halve step until the max residual decreases.
    // Returns alpha in (0, 1] to scale the Newton step (du, dy0..dy3).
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
                break;
            alpha *= 0.5;
        }
        return alpha;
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
