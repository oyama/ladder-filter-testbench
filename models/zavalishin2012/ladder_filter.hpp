// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#pragma once

// Zavalishin-inspired nonlinear TPT/ZDF ladder with a full 1+5 nonlinear
// structure solved as a zero-delay loop.
//
//
// This version is the current best-performing transistor-ladder-inspired
// formulation found in the testbench. The input differential pair is modelled
// by sat(u), while the downstream stages are expressed as current differences
// between successive nonlinear stage outputs.

#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>

namespace zavalishin2012 {

class LadderFilter {
public:
    static constexpr double VT              = 0.026;
    static constexpr double TWO_VT          = 2.0 * VT;
    static constexpr double INV_TWO_VT      = 1.0 / TWO_VT;
    static constexpr float  MAX_RESONANCE_K = 4.5f;
    static constexpr int    MAX_NR_ITER     = 8;
    static constexpr double NR_TOL          = 1.0e-12;

    explicit LadderFilter(float sampling_rate)
        : sampling_rate_(sampling_rate) {
        clear();
        set_cutoff(1000.0f);
        set_resonance(0.0f);
    }

    void clear() {
        s_.fill(0.0);
    }

    void set_cutoff(float cutoff_hz) {
        cutoff_hz_ = std::clamp(cutoff_hz, 1.0f, sampling_rate_ * 0.499f);
        f_ = std::tan(std::numbers::pi * static_cast<double>(cutoff_hz_)
                      / static_cast<double>(sampling_rate_));
    }

    void set_resonance(float resonance_k) {
        resonance_k_ = std::clamp(resonance_k, 0.0f, MAX_RESONANCE_K);
        r_ = static_cast<double>(resonance_k_);
    }

    float process(float x_in) {
        const double x = static_cast<double>(x_in);
        std::array<double, 5> v = solve_newton(x);
        const double y0 = v[1];
        const double y1 = v[2];
        const double y2 = v[3];
        const double y3 = v[4];

        s_[0] = 2.0 * y0 - s_[0];
        s_[1] = 2.0 * y1 - s_[1];
        s_[2] = 2.0 * y2 - s_[2];
        s_[3] = 2.0 * y3 - s_[3];

        return static_cast<float>(y3);
    }

private:
    std::array<double, 5> solve_newton(double x) const {
        std::array<double, 5> v = initial_guess(x);

        for (int iter = 0; iter < MAX_NR_ITER; ++iter) {
            const std::array<double, 5> r = residuals(v, x);
            const double residual_norm = max_abs(r);
            if (residual_norm < NR_TOL) {
                break;
            }

            const std::array<double, 5> delta = solve_newton_step(v, r);

            for (int i = 0; i < 5; ++i) {
                v[i] += delta[i];
            }
        }

        return v;
    }

    std::array<double, 5> initial_guess(double x) const {
        const double inv1pf = 1.0 / (1.0 + f_);
        const double a = f_ * inv1pf;
        const double b = inv1pf;
        const double G = a * a * a * a;
        const double S = b * (a * a * a * s_[0]
                           + a * a     * s_[1]
                           + a         * s_[2]
                           +             s_[3]);
        const double u = (x - r_ * S) / (1.0 + r_ * G);
        const double y0 = a * u + b * s_[0];
        const double y1 = a * y0 + b * s_[1];
        const double y2 = a * y1 + b * s_[2];
        const double y3 = a * y2 + b * s_[3];

        return {u, y0, y1, y2, y3};
    }

    std::array<double, 5> residuals(const std::array<double, 5>& v, double x) const {
        const double u  = v[0];
        const double y0 = v[1];
        const double y1 = v[2];
        const double y2 = v[3];
        const double y3 = v[4];

        return {
            u - x + r_ * y3,
            y0 - s_[0] - f_ * (sat(u) - sat(y0)),
            y1 - s_[1] - f_ * (sat(y0) - sat(y1)),
            y2 - s_[2] - f_ * (sat(y1) - sat(y2)),
            y3 - s_[3] - f_ * (sat(y2) - sat(y3)),
        };
    }

    std::array<double, 5> solve_newton_step(
        const std::array<double, 5>& v,
        const std::array<double, 5>& r) const {
        const double u  = v[0];
        const double y0 = v[1];
        const double y1 = v[2];
        const double y2 = v[3];
        const double y3 = v[4];

        const double b1 = 1.0 + f_ * sat_prime(y0);
        const double b2 = 1.0 + f_ * sat_prime(y1);
        const double b3 = 1.0 + f_ * sat_prime(y2);
        const double b4 = 1.0 + f_ * sat_prime(y3);

        const double a1 = -f_ * sat_prime(u);
        const double c2 = -f_ * sat_prime(y0);
        const double c3 = -f_ * sat_prime(y1);
        const double c4 = -f_ * sat_prime(y2);

        const double rhs1 = -r[1];
        const double rhs2 = -r[2];
        const double rhs3 = -r[3];
        const double rhs4 = -r[4];

        // Express each stage correction as delta_yN = pN + qN * delta_u.
        const double p1 = rhs1 / b1;
        const double q1 = -a1 / b1;

        const double p2 = (rhs2 - c2 * p1) / b2;
        const double q2 = (-c2 * q1) / b2;

        const double p3 = (rhs3 - c3 * p2) / b3;
        const double q3 = (-c3 * q2) / b3;

        const double p4 = (rhs4 - c4 * p3) / b4;
        const double q4 = (-c4 * q3) / b4;

        const double du = (-r[0] - r_ * p4) / (1.0 + r_ * q4);
        const double dy0 = p1 + q1 * du;
        const double dy1 = p2 + q2 * du;
        const double dy2 = p3 + q3 * du;
        const double dy3 = p4 + q4 * du;

        return {du, dy0, dy1, dy2, dy3};
    }

    static double max_abs(const std::array<double, 5>& v) {
        double m = 0.0;
        for (double x : v) {
            m = std::max(m, std::abs(x));
        }
        return m;
    }

    static double sat(double v) {
        return TWO_VT * std::tanh(v * INV_TWO_VT);
    }

    static double sat_prime(double v) {
        const double t = std::tanh(v * INV_TWO_VT);
        return 1.0 - t * t;
    }

    float sampling_rate_ = 48000.0f;
    float cutoff_hz_     = 1000.0f;
    float resonance_k_   = 0.0f;

    double f_ = 0.0;
    double r_ = 0.0;
    std::array<double, 4> s_{};
};

}  // namespace zavalishin2012
