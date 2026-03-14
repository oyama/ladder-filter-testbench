"""Tests for case_linear_cutoff_accuracy — impulse_to_transfer_function and measure_cutoff_frequency."""

import numpy as np
import pytest

from testbench.plot.case_linear_cutoff_accuracy import (
    impulse_to_transfer_function,
    measure_cutoff_frequency,
)


class TestImpulseToTransferFunction:
    def test_unit_impulse_flat_spectrum(self):
        # The DFT of delta[0] is the all-ones sequence.
        n = 256
        output_v = np.zeros(n)
        output_v[0] = 1.0
        freqs, mag_db = impulse_to_transfer_function(output_v, 48000.0)
        assert freqs is not None
        np.testing.assert_allclose(mag_db, 0.0, atol=1e-6)

    def test_all_zeros_returns_none(self):
        freqs, mag_db = impulse_to_transfer_function(np.zeros(100), 48000.0)
        assert freqs is None
        assert mag_db is None

    def test_output_length(self):
        n = 64
        output_v = np.zeros(n)
        output_v[0] = 1.0
        freqs, mag_db = impulse_to_transfer_function(output_v, 48000.0)
        assert len(freqs) == len(mag_db)
        assert len(freqs) == 8 * n // 2 + 1  # rfft of nfft=8*n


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
