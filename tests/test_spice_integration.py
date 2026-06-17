# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
import shutil
import subprocess
import sys

import pandas as pd
import pytest


@pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice is not installed")
def test_spice_self_oscillation_short_smoke(tmp_path):
    output_csv = tmp_path / "spice_self_osc_short.csv"

    cmd = [
        sys.executable,
        "-m",
        "testbench.spice",
        "self_oscillation_sustain",
        "--sampling-rate",
        "4000",
        "--input-duration",
        "0.01",
        "--observe-duration",
        "0.01",
        "--sim-oversample",
        "1",
        "--output",
        str(output_csv),
    ]
    subprocess.run(cmd, check=True)

    assert output_csv.exists()
    df = pd.read_csv(output_csv)
    required = {
        "cutoff_hz",
        "resonance_k",
        "input_amp",
        "sampling_rate",
        "num_samples",
        "time_s",
        "input_v",
        "output_v",
    }
    assert required.issubset(df.columns)
    assert len(df) > 10
    assert df["output_v"].notna().all()
