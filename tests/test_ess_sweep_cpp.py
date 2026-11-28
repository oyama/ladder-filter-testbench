# SPDX-License-Identifier: MIT
"""Sweep parameters of the C++ ESS cases.

Uses the binary under TESTBENCH_BUILD_DIR (default ./build); skipped if absent.
"""

import subprocess

import numpy as np
import pandas as pd
import pytest

from testbench.paths import BUILD_DIR

# Resolved: the tests run the binary from other working directories.
TESTBENCH_BIN = (BUILD_DIR / "testbench").resolve()
MODEL = "huovilainen2004"

pytestmark = pytest.mark.skipif(not TESTBENCH_BIN.exists(), reason="testbench binary not built")


def _run(*args, cwd=None):
    return subprocess.run(
        [str(TESTBENCH_BIN), *args], capture_output=True, text=True, cwd=cwd, check=False
    )


def _quick_case(tmp_path, *extra, output="out.csv"):
    """A case that finishes in milliseconds."""
    return _run(
        "linear_frequency_response",
        "--models",
        MODEL,
        "--sampling-rate",
        "8000",
        "--duration",
        "0.01",
        "--output",
        output,
        *extra,
        cwd=tmp_path,
    )


def test_harmonic_sweep_with_empty_frequency_range_is_rejected(tmp_path):
    """At 8 kHz the end frequency is capped to 3600 Hz, equal to --f-start."""
    out = tmp_path / "hs.csv"
    result = _run(
        "nonlinear_harmonic_spectra",
        "--models",
        MODEL,
        "--sampling-rate",
        "8000",
        "--f-start",
        "3600",
        "--duration",
        "0.05",
        "--output",
        str(out),
    )
    assert result.returncode != 0
    assert "must be above --f-start" in result.stderr


def test_harmonic_spectra_csv_records_the_sweep_actually_played(tmp_path):
    result = _run(
        "nonlinear_harmonic_spectra",
        "--models",
        MODEL,
        "--sampling-rate",
        "8000",
        "--duration",
        "0.05",
        "--f-start",
        "50",
        "--output",
        str(tmp_path / "hs.csv"),
    )
    assert result.returncode == 0, result.stderr
    df = pd.read_csv(tmp_path / "hs.csv")
    assert df["duration_s"].iloc[0] == pytest.approx(0.05)
    assert df["f_start_hz"].iloc[0] == pytest.approx(50.0)
    assert df["f_end_hz"].iloc[0] == pytest.approx(3600.0)  # default 100 kHz capped at 0.45 * fs
    assert len(df) == 400


def test_linear_descending_sweep_is_accepted_and_empty_range_rejected(tmp_path):
    down = _quick_case(
        tmp_path, "--f-start", "1000", "--f-end", "100", output=str(tmp_path / "down.csv")
    )
    assert down.returncode == 0, down.stderr
    assert np.isfinite(pd.read_csv(tmp_path / "down.csv").to_numpy()).all()

    empty = _quick_case(
        tmp_path, "--f-start", "1000", "--f-end", "1000", output=str(tmp_path / "empty.csv")
    )
    assert empty.returncode != 0
    assert "must differ from --f-start" in empty.stderr
