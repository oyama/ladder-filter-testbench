// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#pragma once

// Zavalishin (2012) nonlinear TPT/ZDF transistor-cascade ladder filter.
//
// Variant:
//   This model keeps the zavalishin2012 ladder structure, parameter mapping,
//   Newton solve, and state update identical to the base implementation, but
//   replaces the transistor tanh() nonlinearity with an arctangent saturator:
//
//     sat(v) = (4*VT/pi) * atan((pi/2) * v / (2*VT))
//
//   This keeps unit slope at the origin and the same ±2*VT asymptotes as the
//   base model.

#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>

namespace zavalishin2012_atan {

class LadderFilter {
public:
    static constexpr double VT              = 0.026;
    static constexpr double TWO_VT          = 2.0 * VT;
    static constexpr double PI              = std::numbers::pi_v<double>;
    static constexpr double ATAN_SHAPE      = PI * 0.5;
    static constexpr double ATAN_SCALE      = (2.0 * TWO_VT) / PI;
    static constexpr float  MAX_RESONANCE_K = 4.5f;
    static constexpr int    MAX_NR_ITER     = 24;
    static constexpr double NR_TOL          = 1.0e-12;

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

        double u  = u_prev_;
        double y0 = y_prev_[0];
        double y1 = y_prev_[1];
        double y2 = y_prev_[2];
        double y3 = y_prev_[3];

        bool converged = false;
        for (int iter = 0; iter < MAX_NR_ITER; ++iter) {
            const double su = sat(u);
            const double s0 = sat(y0);
            const double s1 = sat(y1);
            const double s2 = sat(y2);
            const double s3 = sat(y3);

            const double spu = sat_prime(u);
            const double sp0 = sat_prime(y0);
            const double sp1 = sat_prime(y1);
            const double sp2 = sat_prime(y2);
            const double sp3 = sat_prime(y3);

            const double res0 = u  - x + r_ * y3;
            const double res1 = y0 - s_[0] - f_ * (su - s0);
            const double res2 = y1 - s_[1] - f_ * (s0 - s1);
            const double res3 = y2 - s_[2] - f_ * (s1 - s2);
            const double res4 = y3 - s_[3] - f_ * (s2 - s3);

            if (std::max({std::abs(res0), std::abs(res1), std::abs(res2),
                          std::abs(res3), std::abs(res4)}) < NR_TOL) {
                converged = true;
                break;
            }

            const double b1 = 1.0 + f_ * sp0;
            const double c2 = -f_ * sp0;
            const double b2 = 1.0 + f_ * sp1;
            const double c3 = -f_ * sp1;
            const double b3 = 1.0 + f_ * sp2;
            const double c4 = -f_ * sp2;
            const double b4 = 1.0 + f_ * sp3;
            const double a1 = -f_ * spu;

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

        if (!std::isfinite(u)  || !std::isfinite(y0) || !std::isfinite(y1) ||
            !std::isfinite(y2) || !std::isfinite(y3)) {
            clear();
            return 0.0f;
        }
        if (!converged)
            return static_cast<float>(y_prev_[3]);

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
    static double sat(double v) {
        return ATAN_SCALE * std::atan(ATAN_SHAPE * v / TWO_VT);
    }

    static double sat_prime(double v) {
        const double a = ATAN_SHAPE / TWO_VT;
        const double av = a * v;
        return 1.0 / (1.0 + av * av);
    }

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
            const double su_t = sat(u_t);
            const double s0_t = sat(y0_t);
            const double s1_t = sat(y1_t);
            const double s2_t = sat(y2_t);
            const double s3_t = sat(y3_t);
            const double nr0  = u_t  - x + r_ * y3_t;
            const double nr1  = y0_t - s_[0] - f_ * (su_t - s0_t);
            const double nr2  = y1_t - s_[1] - f_ * (s0_t - s1_t);
            const double nr3  = y2_t - s_[2] - f_ * (s1_t - s2_t);
            const double nr4  = y3_t - s_[3] - f_ * (s2_t - s3_t);
            if (std::max({std::abs(nr0), std::abs(nr1), std::abs(nr2),
                          std::abs(nr3), std::abs(nr4)}) < res_max)
                return alpha;
            alpha *= 0.5;
        }
        return 0.0;
    }

    void update_coefficients() {
        f_  = std::tan(std::numbers::pi * static_cast<double>(cutoff_hz_)
                       / static_cast<double>(sampling_rate_));
        r_  = static_cast<double>(resonance_k_);
    }

    float sampling_rate_ = 48000.0f;
    float cutoff_hz_     = 1000.0f;
    float resonance_k_   = 0.0f;

    double f_  = 0.0;
    double r_  = 0.0;

    std::array<double, 4> s_{};
    double u_prev_ = 0.0;
    std::array<double, 4> y_prev_{};
};

}  // namespace zavalishin2012_atan
