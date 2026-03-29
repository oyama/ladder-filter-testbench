// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#pragma once

// Zavalishin (2012) nonlinear TPT/ZDF transistor-cascade ladder filter.
//
// Reference:
//   V. Zavalishin, "The Art of VA Filter Design", rev. 2.1.2, 2020.
//   PDF:
//   https://www.native-instruments.com/fileadmin/ni_media/downloads/pdf/VAFilterDesign_2.1.2.pdf
//
// Provenance:
//   This is an original C++ implementation written from the equations in the
//   book, not a copy of an upstream codebase. The ladder equations and the
//   Newton-Raphson solve are kept separate here so that the filter structure
//   itself stays readable at the call site.
//
// Structure:
//   Nonlinearity is distributed across the full 1+4 ladder:
//     input      : tanh
//     stage 1..4 : tanh
//     F0 return  : no extra saturator
//
// Residuals (§6.9, bilinear/trapezoidal discretisation):
//   F0: u  − x + r·y3                          = 0
//   F1: y0 − s0 − f·(sat(u)  − sat(y0))        = 0
//   F2: y1 − s1 − f·(sat(y0) − sat(y1))        = 0
//   F3: y2 − s2 − f·(sat(y1) − sat(y2))        = 0
//   F4: y3 − s3 − f·(sat(y2) − sat(y3))        = 0
// with f = tan(pi*fc/fs), then trapezoidal state update s_i <- 2*y_i - s_i.

#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>

#include "newton_raphson_ladder_solver.hpp"

namespace zavalishin2012 {

using Unknowns = ::zavalishin2012::Unknowns;
using Residuals = ::zavalishin2012::Residuals;
using JacobianBands = ::zavalishin2012::JacobianBands;
using SolverResult = ::zavalishin2012::SolverResult;

class LadderFilter {
   public:
    // 1+4 stage nonlinear structure:
    //   input + all four ladder sections use the same tanh saturator,
    //   while the feedback term itself is linear.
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
        s_.fill(0.0);
        newton_raphson_.clear();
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
        const SolverResult result = newton_raphson_.solve(*this, static_cast<double>(x_in));

        if (!result.finite) {
            clear();
            return 0.0f;
        }
        if (!result.converged) {
            return static_cast<float>(newton_raphson_.previous_output());
        }

        newton_raphson_.commit_solution(*this, result);
        return static_cast<float>(result.solution.y3);
    }

   private:
    static double saturator(double v) {
        return TWO_VT * std::tanh(v * INV_TWO_VT);
    }

    static double saturator_prime(double v) {
        const double t = std::tanh(v * INV_TWO_VT);
        return 1.0 - t * t;
    }

    static double input_nl(double v) {
        return saturator(v);
    }
    static double stage1_nl(double v) {
        return saturator(v);
    }
    static double stage2_nl(double v) {
        return saturator(v);
    }
    static double stage3_nl(double v) {
        return saturator(v);
    }
    static double stage4_nl(double v) {
        return saturator(v);
    }

    static double input_nl_prime(double v) {
        return saturator_prime(v);
    }
    static double stage1_nl_prime(double v) {
        return saturator_prime(v);
    }
    static double stage2_nl_prime(double v) {
        return saturator_prime(v);
    }
    static double stage3_nl_prime(double v) {
        return saturator_prime(v);
    }
    static double stage4_nl_prime(double v) {
        return saturator_prime(v);
    }

    static double feedback_nl(double v) {
        return v;
    }
    static double feedback_nl_prime(double) {
        return 1.0;
    }

    // Called back by NewtonRaphsonLadderSolver.
    // Defines the 5-unknown ladder equations (u, y0..y3) to be solved by NR.
    Residuals evaluate_residuals(double x, const Unknowns& vars) const {
        const double su = input_nl(vars.u);
        const double s0 = stage1_nl(vars.y0);
        const double s1 = stage2_nl(vars.y1);
        const double s2 = stage3_nl(vars.y2);
        const double s3 = stage4_nl(vars.y3);
        return Residuals{
            vars.u - x + r_ * feedback_nl(vars.y3),
            vars.y0 - s_[0] - f_ * (su - s0),
            vars.y1 - s_[1] - f_ * (s0 - s1),
            vars.y2 - s_[2] - f_ * (s1 - s2),
            vars.y3 - s_[3] - f_ * (s2 - s3),
        };
    }

    friend class ::zavalishin2012::NewtonRaphsonLadderSolver;

    void update_coefficients() {
        f_ = std::tan(std::numbers::pi * static_cast<double>(cutoff_hz_) /
                      static_cast<double>(sampling_rate_));
        r_ = static_cast<double>(resonance_k_);
    }

    float sampling_rate_ = 48000.0f;
    float cutoff_hz_ = 1000.0f;
    float resonance_k_ = 0.0f;

    double f_ = 0.0;
    double r_ = 0.0;
    std::array<double, 4> s_{};
    NewtonRaphsonLadderSolver newton_raphson_{};
};

}  // namespace zavalishin2012
