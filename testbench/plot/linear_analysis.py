# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
from __future__ import annotations

import numpy as np

from .case_linear_frequency_response import compute_frequency_response


def linear_ticks_in_range(lower, upper, step=1000):
    start = int(np.ceil(lower / step) * step)
    ticks = list(range(start, int(upper) + 1, step))
    if lower <= 0 <= upper and 0 not in ticks:
        ticks = [0] + ticks
    return ticks if len(ticks) >= 2 else [lower, upper]


def compute_cutoff_summary_data(df, measure_fn):
    """Measure one scalar from each cutoff-specific response curve."""
    cutoff_values = sorted(df["cutoff_hz"].unique())
    nominal_fcs = []
    measured_values = []

    for cutoff_hz in cutoff_values:
        group = df[df["cutoff_hz"] == cutoff_hz].sort_values("time_s")
        sampling_rate = float(group["sampling_rate"].iloc[0])
        input_v = group["input_v"].to_numpy()
        output_v = group["output_v"].to_numpy()
        freqs, mag_db = compute_frequency_response(input_v, output_v, sampling_rate)
        measured = measure_fn(freqs, mag_db)
        if np.isnan(measured):
            continue
        nominal_fcs.append(cutoff_hz)
        measured_values.append(measured)

    return np.array(nominal_fcs), np.array(measured_values)
