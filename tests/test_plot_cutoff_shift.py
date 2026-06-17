# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Tests for case_nonlinear_cutoff_shift — _find_peak."""

import numpy as np
import pytest

from testbench.plot.case_nonlinear_cutoff_shift import _find_peak


class TestFindPeak:
    def _parabolic_gains(self, freqs, peak_hz):
        """Build gains that form a perfect downward parabola in log-frequency space."""
        log_f = np.log10(freqs)
        log_peak = np.log10(peak_hz)
        return -((log_f - log_peak) ** 2) + 1.0

    def test_clear_parabolic_peak(self):
        # Data is exactly a downward parabola in log space, peak at 100 Hz.
        freqs = np.array([50.0, 70.0, 100.0, 140.0, 200.0])
        gains = self._parabolic_gains(freqs, 100.0)
        pf, pg = _find_peak(freqs, gains)
        assert abs(pf - 100.0) < 0.1
        assert pg == pytest.approx(1.0, abs=1e-6)

    def test_concave_up_returns_nan(self):
        # Concave-up parabola (valley at center) — a > 0 → rejected.
        freqs = np.array([50.0, 70.0, 100.0, 140.0, 200.0])
        log_f = np.log10(freqs)
        gains = (log_f - np.log10(100.0)) ** 2  # upward-opening
        pf, pg = _find_peak(freqs, gains)
        assert np.isnan(pf)
        assert np.isnan(pg)

    def test_all_nan_gains_returns_nan(self):
        freqs = np.array([100.0, 200.0, 400.0])
        gains = np.full(3, np.nan)
        pf, pg = _find_peak(freqs, gains)
        assert np.isnan(pf)
        assert np.isnan(pg)

    def test_too_few_valid_points_returns_nan(self):
        # Only two non-NaN points — insufficient for quadratic fit (needs ≥ 3).
        freqs = np.array([100.0, 200.0, 400.0, 800.0, 1600.0])
        gains = np.array([np.nan, 1.0, np.nan, 0.9, np.nan])
        pf, pg = _find_peak(freqs, gains)
        assert np.isnan(pf)
        assert np.isnan(pg)

    def test_peak_at_sweep_boundary_returns_nan(self):
        # The fitted parabola vertex must lie strictly inside (lf_lo, lf_hi).
        # Here the data monotonically decreases, so the vertex falls below lf_lo.
        freqs = np.array([100.0, 200.0, 400.0, 800.0, 1600.0])
        gains = np.array([5.0, 4.0, 3.0, 2.0, 1.0])  # peak_idx == 0
        pf, pg = _find_peak(freqs, gains)
        assert np.isnan(pf)
        assert np.isnan(pg)
