# SPDX-License-Identifier: MIT
"""Stimulus accuracy of the C++ nonlinear_drive_sweep case.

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


@pytest.mark.parametrize("fs", [96000, 384000])
def test_drive_sweep_sawtooth_runs_at_the_nominal_frequency(tmp_path, fs):
    """Compare the fundamental's phase advance between two halves of the window.

    A sawtooth at exactly f0 advances by 2*pi*f0*half/fs. Accumulating time in
    float made it run 0.14 % fast at 96 kHz and 0.44 % slow at 384 kHz, which
    shows up here as 0.04 rad and 0.14 rad respectively.
    """
    result = _run(
        "nonlinear_drive_sweep",
        "--models",
        MODEL,
        "--sampling-rate",
        str(fs),
        "--n-amps",
        "2",
        "--output",
        str(tmp_path / "ds.csv"),
    )
    assert result.returncode == 0, result.stderr
    df = pd.read_csv(tmp_path / "ds.csv")
    f0 = float(df["freq_hz"].iloc[0])
    y = df[df["input_amp"] == df["input_amp"].max()]["output_v"].to_numpy(dtype=np.float64)

    half = len(y) // 2
    n = np.arange(half)
    probe = np.exp(-2j * np.pi * f0 * n / fs) * np.hanning(half)
    measured = np.angle(np.sum(y[half : 2 * half] * probe) / np.sum(y[:half] * probe))
    expected = np.angle(np.exp(2j * np.pi * f0 * half / fs))
    error = np.angle(np.exp(1j * (measured - expected)))

    assert abs(error) < 5e-3
