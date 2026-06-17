# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Tests for linear cutoff helpers."""

import numpy as np

from testbench.plot.case_linear_cutoff_accuracy import measure_cutoff_frequency
from testbench.plot.case_linear_frequency_response import compute_frequency_response_impulse


class TestImpulseToTransferFunction:
    def test_unit_impulse_flat_spectrum(self):
        # The DFT of delta[0] is the all-ones sequence.
        n = 256
        input_v = np.zeros(n)
        input_v[0] = 1.0
        output_v = np.zeros(n)
        output_v[0] = 1.0
        freqs, mag_db = compute_frequency_response_impulse(input_v, output_v, 48000.0)
        np.testing.assert_allclose(mag_db, 0.0, atol=1e-6)

    def test_output_length(self):
        n = 64
        input_v = np.zeros(n)
        input_v[0] = 1.0
        output_v = np.zeros(n)
        output_v[0] = 1.0
        freqs, mag_db = compute_frequency_response_impulse(input_v, output_v, 48000.0)
        assert len(freqs) == len(mag_db)
        assert len(freqs) == 131073  # rfft of max(nextpow2(2*n), 2^18)


class TestMeasureCutoffFrequency:
    def test_first_order_lowpass(self):
        # |H(f)| = 1/sqrt(1+(f/fc)^2).  The -3 dB point is exactly at fc.
        fc = 500.0
        freqs = np.linspace(0.0, 2000.0, 2001)
        mag_db = 20.0 * np.log10(1.0 / np.sqrt(1.0 + (freqs / fc) ** 2))
        result = measure_cutoff_frequency(freqs, mag_db)
        assert abs(result - fc) < 1.0

    def test_flat_response_returns_nan(self):
        # Flat spectrum: no crossing below the reference level.
        freqs = np.linspace(0.0, 1000.0, 100)
        mag_db = np.zeros(100)
        assert np.isnan(measure_cutoff_frequency(freqs, mag_db))

    def test_crossing_interpolation(self):
        # Construct a response where the -3 dB crossing is at exactly 300 Hz
        # by placing samples exactly on the -3 dB boundary.
        DB3 = 3.010299956639812
        freqs = np.array([0.0, 100.0, 200.0, 300.0, 400.0])
        # Peak at index 0 (0 dB), drops to exactly -3 dB at index 3.
        mag_db = np.array([0.0, -1.0, -2.0, -DB3, -5.0])
        result = measure_cutoff_frequency(freqs, mag_db)
        assert abs(result - 300.0) < 0.5
