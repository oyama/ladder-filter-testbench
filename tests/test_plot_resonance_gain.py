# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Tests for linear resonance helpers."""

import numpy as np

from testbench.plot.case_linear_frequency_response import compute_frequency_response_impulse
from testbench.plot.case_linear_resonance_gain import measure_q_factor


class TestImpulseToMagDb:
    def test_unit_impulse_zero_db_everywhere(self):
        # DFT of delta[0] is all-ones; normalised to DC gives 0 dB everywhere.
        n = 256
        input_v = np.zeros(n)
        input_v[0] = 1.0
        output_v = np.zeros(n)
        output_v[0] = 1.0
        freqs, mag_db = compute_frequency_response_impulse(input_v, output_v, 48000.0)
        np.testing.assert_allclose(mag_db, 0.0, atol=1e-6)

    def test_input_amplitude_normalisation(self):
        # Scale the impulse by a constant; the dB values should be unchanged.
        n = 128
        input_v = np.zeros(n)
        input_v[0] = 3.7
        output_v = np.zeros(n)
        output_v[0] = 3.7
        freqs, mag_db = compute_frequency_response_impulse(input_v, output_v, 48000.0)
        np.testing.assert_allclose(mag_db, 0.0, atol=1e-6)


class TestMeasureQFactor:
    def _lorentzian_mag_db(self, freqs, fc, bw):
        # Build mag_db as 20*log10(H_lin / H_lin(0)), where
        # H_lin(f) = 1/sqrt(1+((f-fc)/(bw/2))^2).
        # The peak is at fc with a large positive dB value relative to DC.
        H = 1.0 / np.sqrt(1.0 + ((freqs - fc) / (bw / 2.0)) ** 2)
        dc = H[0]
        return 20.0 * np.log10(H / dc)

    def test_known_q(self):
        # fc=2000 Hz, bw=200 Hz → Q = 10.
        # Crossings at fc ± 100 Hz → f_upper - f_lower = 200 Hz.
        fc, bw = 2000.0, 200.0
        freqs = np.linspace(0.0, 8000.0, 80001)  # 0.1 Hz resolution
        mag_db = self._lorentzian_mag_db(freqs, fc, bw)
        q = measure_q_factor(freqs, mag_db)
        assert abs(q - fc / bw) < 0.1

    def test_shallow_peak_returns_nan(self):
        # Peak < 0.5 dB → function returns NaN without attempting measurement.
        freqs = np.linspace(0.0, 4000.0, 4001)
        mag_db = np.zeros(4001)  # flat 0 dB → peak_db == 0 < 0.5
        assert np.isnan(measure_q_factor(freqs, mag_db))

    def test_no_upper_crossing_returns_nan(self):
        # Peak at the last sample → the upper search loop has no room to run.
        freqs = np.linspace(0.0, 1000.0, 1001)
        mag_db = freqs / 1000.0 * 10.0  # 0..10 dB, monotone increasing
        # peak_idx == len(freqs)-1, so range(peak_idx, len(freqs)-1) is empty.
        assert np.isnan(measure_q_factor(freqs, mag_db))
