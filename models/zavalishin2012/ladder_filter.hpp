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
    static constexpr int    MAX_NR_ITER     = 24;
    static constexpr double NR_TOL          = 1.0e-12;
    static constexpr double JAC_EPS         = 1.0e-7;

    explicit LadderFilter(float sampling_rate)
        : sampling_rate_(sampling_rate) {
        clear();
        set_cutoff(1000.0f);
        set_resonance(0.0f);
    }

    void clear() {
        f_ = 0.0;
        r_ = 0.0;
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

            std::array<std::array<double, 6>, 5> aug = numeric_jacobian(v, r, x);

            solve_linear_5x5(aug);

            std::array<double, 5> delta{};
            for (int i = 0; i < 5; ++i) {
                delta[i] = aug[i][5];
            }

            double step_scale = limit_step(aug);
            std::array<double, 5> v_trial = v;
            for (int ls = 0; ls < 12; ++ls) {
                for (int i = 0; i < 5; ++i) {
                    v_trial[i] = v[i] + step_scale * delta[i];
                }
                if (max_abs(residuals(v_trial, x)) < residual_norm) {
                    break;
                }
                step_scale *= 0.5;
            }
            v = v_trial;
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

    std::array<std::array<double, 6>, 5> numeric_jacobian(
        const std::array<double, 5>& v,
        const std::array<double, 5>& r,
        double x) const {
        std::array<std::array<double, 6>, 5> aug{};
        for (int row = 0; row < 5; ++row) {
            aug[row][5] = -r[row];
        }

        for (int col = 0; col < 5; ++col) {
            const double h = JAC_EPS * std::max(1.0, std::abs(v[col]));
            auto vp = v;
            auto vm = v;
            vp[col] += h;
            vm[col] -= h;

            const auto rp = residuals(vp, x);
            const auto rm = residuals(vm, x);
            for (int row = 0; row < 5; ++row) {
                aug[row][col] = (rp[row] - rm[row]) / (2.0 * h);
            }
        }

        return aug;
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

    static void solve_linear_5x5(std::array<std::array<double, 6>, 5>& a) {
        for (int pivot = 0; pivot < 5; ++pivot) {
            int best = pivot;
            for (int row = pivot + 1; row < 5; ++row) {
                if (std::abs(a[row][pivot]) > std::abs(a[best][pivot])) {
                    best = row;
                }
            }
            if (best != pivot) {
                std::swap(a[best], a[pivot]);
            }

            const double inv_pivot = 1.0 / a[pivot][pivot];
            for (int col = pivot; col < 6; ++col) {
                a[pivot][col] *= inv_pivot;
            }

            for (int row = 0; row < 5; ++row) {
                if (row == pivot) {
                    continue;
                }
                const double factor = a[row][pivot];
                if (factor == 0.0) {
                    continue;
                }
                for (int col = pivot; col < 6; ++col) {
                    a[row][col] -= factor * a[pivot][col];
                }
            }
        }
    }

    static double limit_step(const std::array<std::array<double, 6>, 5>& a) {
        double max_step = 0.0;
        for (int row = 0; row < 5; ++row) {
            max_step = std::max(max_step, std::abs(a[row][5]));
        }
        if (max_step <= 1.0) {
            return 1.0;
        }
        return 1.0 / max_step;
    }

    float sampling_rate_ = 48000.0f;
    float cutoff_hz_     = 1000.0f;
    float resonance_k_   = 0.0f;

    double f_ = 0.0;
    double r_ = 0.0;
    std::array<double, 4> s_{};
};

}  // namespace zavalishin2012
