// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>

#include "newton_raphson_ladder_solver.hpp"

namespace zavalishin2012_float {

using Unknowns = ::zavalishin2012_float::Unknowns;
using Residuals = ::zavalishin2012_float::Residuals;
using JacobianBands = ::zavalishin2012_float::JacobianBands;
using SolverResult = ::zavalishin2012_float::SolverResult;

class LadderFilter {
   public:
    static constexpr float VT = 0.026f;
    static constexpr float TWO_VT = 2.0f * VT;
    static constexpr float INV_TWO_VT = 1.0f / TWO_VT;
    static constexpr float MAX_RESONANCE_K = 4.5f;

    explicit LadderFilter(float sampling_rate) : sampling_rate_(sampling_rate) {
        clear();
        set_cutoff(1000.0f);
        set_resonance(0.0f);
    }

    void clear() {
        s_.fill(0.0f);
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
        const SolverResult result = newton_raphson_.solve(*this, x_in);

        if (!result.finite) {
            clear();
            return 0.0f;
        }
        if (!result.converged) {
            return newton_raphson_.previous_output();
        }

        newton_raphson_.commit_solution(*this, result);
        return result.solution.y3;
    }

   private:
    static float saturator(float v) {
        return TWO_VT * std::tanh(v * INV_TWO_VT);
    }

    static float saturator_prime(float v) {
        const float t = std::tanh(v * INV_TWO_VT);
        return 1.0f - t * t;
    }

    static float input_nl(float v) { return saturator(v); }
    static float stage1_nl(float v) { return saturator(v); }
    static float stage2_nl(float v) { return saturator(v); }
    static float stage3_nl(float v) { return saturator(v); }
    static float stage4_nl(float v) { return saturator(v); }

    static float input_nl_prime(float v) { return saturator_prime(v); }
    static float stage1_nl_prime(float v) { return saturator_prime(v); }
    static float stage2_nl_prime(float v) { return saturator_prime(v); }
    static float stage3_nl_prime(float v) { return saturator_prime(v); }
    static float stage4_nl_prime(float v) { return saturator_prime(v); }

    static float feedback_nl(float v) { return v; }
    static float feedback_nl_prime(float) { return 1.0f; }

    Residuals evaluate_residuals(float x, const Unknowns& vars) const {
        const float su = input_nl(vars.u);
        const float s0 = stage1_nl(vars.y0);
        const float s1 = stage2_nl(vars.y1);
        const float s2 = stage3_nl(vars.y2);
        const float s3 = stage4_nl(vars.y3);
        return Residuals{
            vars.u - x + r_ * feedback_nl(vars.y3),
            vars.y0 - s_[0] - f_ * (su - s0),
            vars.y1 - s_[1] - f_ * (s0 - s1),
            vars.y2 - s_[2] - f_ * (s1 - s2),
            vars.y3 - s_[3] - f_ * (s2 - s3),
        };
    }

    friend class ::zavalishin2012_float::NewtonRaphsonLadderSolver;

    void update_coefficients() {
        f_ = std::tan(std::numbers::pi_v<float> * cutoff_hz_ / sampling_rate_);
        r_ = resonance_k_;
    }

    float sampling_rate_ = 48000.0f;
    float cutoff_hz_ = 1000.0f;
    float resonance_k_ = 0.0f;

    float f_ = 0.0f;
    float r_ = 0.0f;
    std::array<float, 4> s_{};
    NewtonRaphsonLadderSolver newton_raphson_{};
};

}  // namespace zavalishin2012_float
