# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
from __future__ import annotations

import math

import numpy as np


def chirp_phase(time_s, f_start, f_end, duration_s):
    L = duration_s / math.log(f_end / f_start)
    return 2.0 * math.pi * f_start * L * (np.exp(time_s / L) - 1.0)


def chirp_time_for_frequency(freq_hz, f_start, f_end, duration_s):
    L = duration_s / math.log(f_end / f_start)
    return L * np.log(freq_hz / f_start)


def extract_gain_curve_from_chirp(
    time_s,
    output_v,
    input_amp,
    f_start,
    f_end,
    duration_s,
    analysis_freqs,
    window_cycles=6.0,
):
    time_s = np.asarray(time_s, dtype=float)
    output_v = np.asarray(output_v, dtype=float)
    analysis_freqs = np.asarray(analysis_freqs, dtype=float)

    phi = chirp_phase(time_s, f_start, f_end, duration_s)
    gains = np.full_like(analysis_freqs, np.nan, dtype=float)

    for idx, freq_hz in enumerate(analysis_freqs):
        t0 = chirp_time_for_frequency(freq_hz, f_start, f_end, duration_s)
        half_window_s = 0.5 * window_cycles / freq_hz
        lo = np.searchsorted(time_s, t0 - half_window_s)
        hi = np.searchsorted(time_s, t0 + half_window_s)
        if hi - lo < 8:
            continue

        y = output_v[lo:hi]
        local_phi = phi[lo:hi]
        window = np.hanning(len(y))
        if np.all(window == 0.0):
            continue

        ref = np.exp(-1j * local_phi)
        coeff = np.sum(window * y * ref) / np.sum(window)
        amplitude = 2.0 * np.abs(coeff)
        if amplitude <= 0.0:
            continue
        gains[idx] = 20.0 * np.log10(amplitude / input_amp)

    return gains
