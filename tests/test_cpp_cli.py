# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""CLI behavior tests for the C++ testbench executable."""

from pathlib import Path
import subprocess

import pytest


ROOT_DIR = Path(__file__).resolve().parent.parent
TESTBENCH_BIN = ROOT_DIR / "build" / "testbench"


@pytest.mark.skipif(not TESTBENCH_BIN.exists(), reason="build/testbench is not available")
def test_cpp_cli_rejects_unknown_option():
    result = subprocess.run(
        [str(TESTBENCH_BIN), "linear_frequency_response", "--models", "huovilainen2004", "--case"],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "unknown option: --case" in result.stderr


@pytest.mark.skipif(not TESTBENCH_BIN.exists(), reason="build/testbench is not available")
def test_cpp_cli_rejects_non_numeric_float():
    result = subprocess.run(
        [str(TESTBENCH_BIN), "linear_cutoff_accuracy", "--models", "huovilainen2004",
         "--cutoff", "notanumber"],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "invalid numeric value for --cutoff" in result.stderr


@pytest.mark.skipif(not TESTBENCH_BIN.exists(), reason="build/testbench is not available")
def test_cpp_cli_rejects_non_integer():
    result = subprocess.run(
        [str(TESTBENCH_BIN), "nonlinear_drive_sweep", "--models", "huovilainen2004",
         "--n-amps", "xx"],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "invalid integer value for --n-amps" in result.stderr
