# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
import pytest

import numpy as np

from testbench.plot import case_nonlinear_cutoff_sweep
from testbench.plot import case_nonlinear_drive_sweep


def _constant_harmonics(x, h2_db, other_db=-30.0):
    # Columns are H1..H9 in dB relative to H1.
    row = [0.0, h2_db, other_db, other_db, other_db, other_db, other_db, other_db, other_db]
    return np.array([row for _ in x], dtype=np.float64)


def test_cutoff_sweep_metrics_regression_h2_linear_rmse(monkeypatch):
    spice_x = np.array([100.0, 200.0, 400.0], dtype=np.float64)
    model_x = np.array([100.0, 200.0, 400.0], dtype=np.float64)
    spice_y = _constant_harmonics(spice_x, h2_db=-20.0)
    model_y = _constant_harmonics(model_x, h2_db=-14.0)

    def fake_analyze(df):
        if df == "spice":
            return spice_x, spice_y
        return model_x, model_y

    monkeypatch.setattr(case_nonlinear_cutoff_sweep, "_analyze_model_df", fake_analyze)

    metrics = case_nonlinear_cutoff_sweep.compute_metrics({"spice": "spice", "model": "model"})
    expected_h2 = abs(10.0 ** (-14.0 / 20.0) - 10.0 ** (-20.0 / 20.0))
    assert metrics["model"]["H2 RMSE (lin, H1=1)"] == pytest.approx(expected_h2, rel=1e-6)
    assert metrics["model"]["H3 RMSE (lin, H1=1)"] == pytest.approx(0.0, abs=1e-12)


def test_drive_sweep_metrics_regression_h2_linear_rmse(monkeypatch):
    amps = np.array([0.01, 0.1], dtype=np.float64)
    spice_y = _constant_harmonics(amps, h2_db=-20.0)
    model_y = _constant_harmonics(amps, h2_db=-14.0)

    def fake_analyze(df, resonance_k, n_harmonics=9):
        if df == "spice":
            return amps, spice_y
        return amps, model_y

    monkeypatch.setattr(case_nonlinear_drive_sweep, "_analyze_model_df", fake_analyze)

    metrics = case_nonlinear_drive_sweep.compute_metrics(
        {"spice": "spice", "model": "model"},
        resonance_k=0.0,
    )
    expected_h2 = abs(10.0 ** (-14.0 / 20.0) - 10.0 ** (-20.0 / 20.0))
    assert metrics["model"]["H2 RMSE (lin, H1=1)"] == pytest.approx(expected_h2, rel=1e-6)
    assert metrics["model"]["H3 RMSE (lin, H1=1)"] == pytest.approx(0.0, abs=1e-12)
