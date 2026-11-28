# SPDX-License-Identifier: MIT
"""Regression tests for the C++ testbench binary: CLI validation, atomic CSV
output, and case listing.

Uses the binary under TESTBENCH_BUILD_DIR (default ./build); skipped if absent.
"""

import subprocess

import pytest

from testbench.case_metadata import STABLE_CASE_NAMES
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


def test_list_matches_python_stable_cases():
    lines = _run("--list").stdout.splitlines()
    cases = [line.strip() for line in lines[lines.index("cases:") + 1 : lines.index("models:")]]
    assert tuple(cases) == STABLE_CASE_NAMES


def test_experimental_case_is_still_dispatchable(tmp_path):
    result = _run(
        "audio_rate_cutoff_fm",
        "--models",
        MODEL,
        "--sampling-rate",
        "8000",
        "--duration",
        "0.01",
        "--output",
        str(tmp_path / "fm.csv"),
    )
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "fm.csv").stat().st_size > 0


@pytest.mark.parametrize(
    "flag,value,message",
    [
        ("--sampling-rate", "48000abc", "invalid numeric value for --sampling-rate"),
        ("--cutoff", "nan", "invalid numeric value for --cutoff"),
        ("--cutoff", "-5", "--cutoff must be > 0"),
        ("--duration", "0", "--duration must be > 0"),
        ("--steps-per-octave", "4x", "invalid integer value for --steps-per-octave"),
        ("--n-amps", "-3", "--n-amps must be > 0"),
    ],
)
def test_malformed_and_out_of_range_values_are_rejected(tmp_path, flag, value, message):
    result = _quick_case(tmp_path, flag, value)
    assert result.returncode != 0
    assert message in result.stderr
    assert list(tmp_path.iterdir()) == []


def test_missing_value_is_reported_as_such(tmp_path):
    result = _quick_case(tmp_path, "--cutoff")
    assert result.returncode != 0
    assert "missing value for --cutoff" in result.stderr


def test_option_is_not_consumed_as_another_options_value(tmp_path):
    result = _run(
        "linear_frequency_response", "--models", MODEL, "--output", "--cutoff", "500", cwd=tmp_path
    )
    assert result.returncode != 0
    assert "missing value for --output" in result.stderr
    assert list(tmp_path.iterdir()) == []


def test_signed_values_are_still_accepted_where_meaningful(tmp_path):
    result = _quick_case(tmp_path, "--resonance-k", "0", "--input-amp", "-0.01")
    assert result.returncode == 0, result.stderr


def test_bare_output_filename_is_written_and_leaves_no_partial(tmp_path):
    result = _quick_case(tmp_path)
    assert result.returncode == 0, result.stderr
    assert [p.name for p in tmp_path.iterdir()] == ["out.csv"]


def test_failure_after_writer_opened_keeps_previous_csv(tmp_path):
    """The drive sweep opens its output before reading --input-csv, which is missing."""
    out = tmp_path / "ds.csv"
    out.write_text("previous complete run\n", encoding="utf-8")
    result = _run(
        "nonlinear_drive_sweep",
        "--models",
        MODEL,
        "--input-csv",
        str(tmp_path / "missing.csv"),
        "--output",
        str(out),
    )
    assert result.returncode != 0
    assert "Failed to open input CSV" in result.stderr
    assert out.read_text(encoding="utf-8") == "previous complete run\n"
    assert [p.name for p in tmp_path.iterdir()] == ["ds.csv"]


def test_output_symlink_is_updated_not_replaced(tmp_path):
    target = tmp_path / "real.csv"
    target.write_text("old\n", encoding="utf-8")
    (tmp_path / "current.csv").symlink_to(target)
    result = _quick_case(tmp_path, output=str(tmp_path / "current.csv"))
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "current.csv").is_symlink()
    assert target.read_text(encoding="utf-8").startswith("cutoff_hz,")


def test_output_symlink_to_missing_target_creates_the_target(tmp_path):
    (tmp_path / "current.csv").symlink_to("real.csv")  # relative and dangling
    result = _quick_case(tmp_path, output=str(tmp_path / "current.csv"))
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "current.csv").is_symlink()
    assert (tmp_path / "real.csv").read_text(encoding="utf-8").startswith("cutoff_hz,")


def test_concurrent_writers_to_one_output_publish_a_complete_csv(tmp_path):
    """Writers with two different payloads: the result must be exactly one of them."""
    durations = ["0.01", "0.02"]
    references = []
    for duration in durations:
        name = f"reference{duration}.csv"
        assert _quick_case(tmp_path, "--duration", duration, output=name).returncode == 0
        references.append((tmp_path / name).read_bytes())
    assert references[0] != references[1]

    procs = [
        subprocess.Popen(
            [
                str(TESTBENCH_BIN),
                "linear_frequency_response",
                "--models",
                MODEL,
                "--sampling-rate",
                "8000",
                "--duration",
                durations[i % 2],
                "--output",
                "out.csv",
            ],
            cwd=tmp_path,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        for i in range(8)
    ]
    errors = [proc.communicate(timeout=60)[1] for proc in procs]

    assert [proc.returncode for proc in procs] == [0] * 8, errors
    assert (tmp_path / "out.csv").read_bytes() in references
    assert list(tmp_path.glob("*.partial")) == []
