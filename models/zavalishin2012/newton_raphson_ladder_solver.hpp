// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#pragma once

// Shared ladder-specific Newton-Raphson solver for the five unknowns
//   (u, y0, y1, y2, y3).
//
// Each ladder model owns residual assembly. This solver owns:
//   - warm start from the previous converged solution
//   - Newton step for the 5x5 ladder Jacobian band structure
//   - Jacobian assembly from fixed ladder derivatives
//   - backtracking line search
//   - previous-output fallback on non-convergence
//   - trapezoidal state write-back

#include <algorithm>
#include <array>
#include <cmath>

namespace zavalishin2012 {

struct Unknowns {
    double u = 0.0;
    double y0 = 0.0;
    double y1 = 0.0;
    double y2 = 0.0;
    double y3 = 0.0;
};

struct Residuals {
    double f0 = 0.0;
    double f1 = 0.0;
    double f2 = 0.0;
    double f3 = 0.0;
    double f4 = 0.0;

    double max_abs() const {
        return std::max({std::abs(f0), std::abs(f1), std::abs(f2), std::abs(f3), std::abs(f4)});
    }
};

struct JacobianBands {
    double dF0_dy3 = 0.0;
    double a1 = 0.0;
    double b1 = 0.0;
    double c2 = 0.0;
    double b2 = 0.0;
    double c3 = 0.0;
    double b3 = 0.0;
    double c4 = 0.0;
    double b4 = 0.0;
};

struct SolverResult {
    bool finite = true;
    bool converged = false;
    Unknowns solution{};
};

class NewtonRaphsonLadderSolver {
   public:
    static constexpr int MAX_NR_ITER = 24;
    static constexpr double NR_TOL = 1.0e-12;

    void clear() {
        previous_ = {};
    }

    template <class Model>
    SolverResult solve(const Model& model, double x) const {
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
            const double alpha = backtrack(model, x, vars, delta, residuals.max_abs());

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
        model.s_[0] = 2.0 * result.solution.y0 - model.s_[0];
        model.s_[1] = 2.0 * result.solution.y1 - model.s_[1];
        model.s_[2] = 2.0 * result.solution.y2 - model.s_[2];
        model.s_[3] = 2.0 * result.solution.y3 - model.s_[3];
        model.newton_raphson_.commit(result);
    }

    double previous_output() const {
        return previous_.y3;
    }

   private:
    template <class Model>
    static JacobianBands assemble_jacobian(const Model& model, const Unknowns& vars) {
        const double ds_u = model.input_nl_prime(vars.u);
        const double ds_y0 = model.stage1_nl_prime(vars.y0);
        const double ds_y1 = model.stage2_nl_prime(vars.y1);
        const double ds_y2 = model.stage3_nl_prime(vars.y2);
        const double ds_y3 = model.stage4_nl_prime(vars.y3);
        const double ds_fb = model.feedback_nl_prime(vars.y3);
        return JacobianBands{
            model.r_ * ds_fb,       -model.f_ * ds_u,       1.0 + model.f_ * ds_y0,
            -model.f_ * ds_y0,      1.0 + model.f_ * ds_y1, -model.f_ * ds_y1,
            1.0 + model.f_ * ds_y2, -model.f_ * ds_y2,      1.0 + model.f_ * ds_y3,
        };
    }

    static Unknowns solve_newton_step(const Residuals& residuals, const JacobianBands& jac) {
        const double ib1 = 1.0 / jac.b1;
        const double p1 = -residuals.f1 * ib1;
        const double q1 = -jac.a1 * ib1;
        const double ib2 = 1.0 / jac.b2;
        const double p2 = (-residuals.f2 - jac.c2 * p1) * ib2;
        const double q2 = (-jac.c2 * q1) * ib2;
        const double ib3 = 1.0 / jac.b3;
        const double p3 = (-residuals.f3 - jac.c3 * p2) * ib3;
        const double q3 = (-jac.c3 * q2) * ib3;
        const double ib4 = 1.0 / jac.b4;
        const double p4 = (-residuals.f4 - jac.c4 * p3) * ib4;
        const double q4 = (-jac.c4 * q3) * ib4;
        const double du = (-residuals.f0 - jac.dF0_dy3 * p4) / (1.0 + jac.dF0_dy3 * q4);

        return Unknowns{
            du, p1 + q1 * du, p2 + q2 * du, p3 + q3 * du, p4 + q4 * du,
        };
    }

    template <class Model>
    static double backtrack(const Model& model, double x, const Unknowns& vars,
                            const Unknowns& delta, double res_max) {
        double alpha = 1.0;
        for (int ls = 0; ls < 8; ++ls) {
            const Unknowns trial{
                vars.u + alpha * delta.u,   vars.y0 + alpha * delta.y0, vars.y1 + alpha * delta.y1,
                vars.y2 + alpha * delta.y2, vars.y3 + alpha * delta.y3,
            };
            if (model.evaluate_residuals(x, trial).max_abs() < res_max) {
                return alpha;
            }
            alpha *= 0.5;
        }
        return 0.0;
    }

    mutable Unknowns previous_{};
};

}  // namespace zavalishin2012
