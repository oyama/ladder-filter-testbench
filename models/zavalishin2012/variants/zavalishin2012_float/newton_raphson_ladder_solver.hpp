// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#pragma once

#include <algorithm>
#include <array>
#include <cmath>

namespace zavalishin2012_float {

struct Unknowns {
    float u = 0.0f;
    float y0 = 0.0f;
    float y1 = 0.0f;
    float y2 = 0.0f;
    float y3 = 0.0f;
};

struct Residuals {
    float f0 = 0.0f;
    float f1 = 0.0f;
    float f2 = 0.0f;
    float f3 = 0.0f;
    float f4 = 0.0f;

    float max_abs() const {
        return std::max({std::abs(f0), std::abs(f1), std::abs(f2), std::abs(f3), std::abs(f4)});
    }
};

struct JacobianBands {
    float dF0_dy3 = 0.0f;
    float a1 = 0.0f;
    float b1 = 0.0f;
    float c2 = 0.0f;
    float b2 = 0.0f;
    float c3 = 0.0f;
    float b3 = 0.0f;
    float c4 = 0.0f;
    float b4 = 0.0f;
};

struct SolverResult {
    bool finite = true;
    bool converged = false;
    Unknowns solution{};
};

class NewtonRaphsonLadderSolver {
   public:
    static constexpr int MAX_NR_ITER = 24;
    static constexpr float NR_TOL = 1.0e-6f;

    void clear() {
        previous_ = {};
    }

    template <class Model>
    SolverResult solve(const Model& model, float x) const {
        Unknowns vars = previous_;
        bool converged = false;

        for (int iter = 0; iter < MAX_NR_ITER; ++iter) {
            const Residuals residuals = model.evaluate_residuals(x, vars);
            if (residuals.max_abs() < NR_TOL) {
                converged = true;
                break;
            }

            const JacobianBands jac = assemble_jacobian(model, vars);
            const Unknowns delta = solve_newton_step(residuals, jac);
            const float alpha = backtrack(model, x, vars, delta, residuals.max_abs());

            vars.u += alpha * delta.u;
            vars.y0 += alpha * delta.y0;
            vars.y1 += alpha * delta.y1;
            vars.y2 += alpha * delta.y2;
            vars.y3 += alpha * delta.y3;
        }

        SolverResult result;
        result.finite = std::isfinite(vars.u) && std::isfinite(vars.y0) && std::isfinite(vars.y1) &&
                        std::isfinite(vars.y2) && std::isfinite(vars.y3);
        result.converged = converged;
        result.solution = vars;
        return result;
    }

    void commit(const SolverResult& result) {
        previous_ = result.solution;
    }

    template <class Model>
    void commit_solution(Model& model, const SolverResult& result) const {
        model.s_[0] = 2.0f * result.solution.y0 - model.s_[0];
        model.s_[1] = 2.0f * result.solution.y1 - model.s_[1];
        model.s_[2] = 2.0f * result.solution.y2 - model.s_[2];
        model.s_[3] = 2.0f * result.solution.y3 - model.s_[3];
        model.newton_raphson_.commit(result);
    }

    float previous_output() const {
        return previous_.y3;
    }

   private:
    template <class Model>
    static JacobianBands assemble_jacobian(const Model& model, const Unknowns& vars) {
        const float ds_u = model.input_nl_prime(vars.u);
        const float ds_y0 = model.stage1_nl_prime(vars.y0);
        const float ds_y1 = model.stage2_nl_prime(vars.y1);
        const float ds_y2 = model.stage3_nl_prime(vars.y2);
        const float ds_y3 = model.stage4_nl_prime(vars.y3);
        const float ds_fb = model.feedback_nl_prime(vars.y3);
        return JacobianBands{
            model.r_ * ds_fb,       -model.f_ * ds_u,       1.0f + model.f_ * ds_y0,
            -model.f_ * ds_y0,      1.0f + model.f_ * ds_y1, -model.f_ * ds_y1,
            1.0f + model.f_ * ds_y2, -model.f_ * ds_y2,      1.0f + model.f_ * ds_y3,
        };
    }

    static Unknowns solve_newton_step(const Residuals& residuals, const JacobianBands& jac) {
        const float ib1 = 1.0f / jac.b1;
        const float p1 = -residuals.f1 * ib1;
        const float q1 = -jac.a1 * ib1;
        const float ib2 = 1.0f / jac.b2;
        const float p2 = (-residuals.f2 - jac.c2 * p1) * ib2;
        const float q2 = (-jac.c2 * q1) * ib2;
        const float ib3 = 1.0f / jac.b3;
        const float p3 = (-residuals.f3 - jac.c3 * p2) * ib3;
        const float q3 = (-jac.c3 * q2) * ib3;
        const float ib4 = 1.0f / jac.b4;
        const float p4 = (-residuals.f4 - jac.c4 * p3) * ib4;
        const float q4 = (-jac.c4 * q3) * ib4;
        const float du = (-residuals.f0 - jac.dF0_dy3 * p4) / (1.0f + jac.dF0_dy3 * q4);

        return Unknowns{
            du, p1 + q1 * du, p2 + q2 * du, p3 + q3 * du, p4 + q4 * du,
        };
    }

    template <class Model>
    static float backtrack(const Model& model, float x, const Unknowns& vars, const Unknowns& delta,
                           float res_max) {
        float alpha = 1.0f;
        for (int ls = 0; ls < 8; ++ls) {
            const Unknowns trial{
                vars.u + alpha * delta.u, vars.y0 + alpha * delta.y0, vars.y1 + alpha * delta.y1,
                vars.y2 + alpha * delta.y2, vars.y3 + alpha * delta.y3,
            };
            if (model.evaluate_residuals(x, trial).max_abs() < res_max) {
                return alpha;
            }
            alpha *= 0.5f;
        }
        return 0.0f;
    }

    mutable Unknowns previous_{};
};

}  // namespace zavalishin2012_float
