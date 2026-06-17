# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Shared helpers for SPICE test case modules."""

import csv
import os
from pathlib import Path

import numpy as np


DEFAULT_SIM_OVERSAMPLE = 8


def spice_tmp_dir(build_dir):
    """Per-process scratch directory for generated circuits and raw ngspice output.

    Keyed by PID so that concurrent ngspice invocations (e.g. different
    ``--bjt-model`` runs, or the same case launched twice) cannot clobber each
    other's shared core-include file or wrdata output.
    """
    return Path(build_dir) / "tmp" / "spice" / f"run-{os.getpid()}"


def add_sim_oversample_argument(parser, default=DEFAULT_SIM_OVERSAMPLE):
    parser.add_argument("--sim-oversample", type=int, default=default)


def uniform_sample_times(num_samples, sampling_rate, start_time=0.0):
    dt = 1.0 / float(sampling_rate)
    return start_time + np.arange(int(num_samples), dtype=float) * dt


def resample_signal(time_raw, value_raw, target_times):
    """Resample an irregularly-spaced ngspice transient signal onto uniform target times.

    Uses linear interpolation; clamps to the first/last sample outside the
    original time range rather than extrapolating.
    """
    if len(time_raw) == 0:
        raise ValueError("No transient samples found")
    return np.interp(
        target_times,
        time_raw,
        value_raw,
        left=value_raw[0],
        right=value_raw[-1],
    )


def read_wrdata_rows(wrdata_file, expected_columns):
    """Parse an ngspice wrdata text file into a 2-D NumPy array.

    Skips blank lines and non-numeric header lines.  Trailing underscores on
    number tokens (an ngspice formatting artefact) are stripped before
    conversion.  Raises ValueError if any numeric row has a column count other
    than expected_columns, or if no numeric rows are found at all.
    """
    rows = []
    with wrdata_file.open("r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if not stripped:
                continue
            parts = [x.rstrip("_") for x in stripped.split()]
            try:
                values = [float(x) for x in parts]
            except ValueError:
                continue
            if len(values) != expected_columns:
                raise ValueError(f"Unexpected wrdata row format in {wrdata_file}: {line.rstrip()}")
            rows.append(values)

    if not rows:
        raise ValueError(f"No numeric rows found in {wrdata_file}")

    return np.asarray(rows, dtype=float)


def read_input_signal_csv(input_csv):
    with open(input_csv, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if (
            reader.fieldnames is None
            or "time_s" not in reader.fieldnames
            or "input_v" not in reader.fieldnames
        ):
            raise ValueError(f"Expected time_s,input_v columns in {input_csv}")
        rows = [[float(row["time_s"]), float(row["input_v"])] for row in reader]
    return np.asarray(rows, dtype=float)
