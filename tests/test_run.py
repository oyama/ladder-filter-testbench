# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Tests for testbench/run.py cache-path behavior."""

import io
import importlib
from pathlib import Path
from contextlib import redirect_stdout

import pytest

from testbench import run


def test_build_dir_can_be_overridden_by_environment(monkeypatch):
    custom_build = Path("/tmp/custom-testbench-build")
    monkeypatch.setenv("TESTBENCH_BUILD_DIR", str(custom_build))

    import testbench.paths as paths

    importlib.reload(paths)
    reloaded_run = importlib.reload(run)
    try:
        assert reloaded_run.BUILD_DIR == custom_build
        assert reloaded_run._csv_path("linear_frequency_response", "juce") == (
            custom_build / "results" / "linear_frequency_response" / "juce.csv"
        )
    finally:
        monkeypatch.delenv("TESTBENCH_BUILD_DIR", raising=False)
        importlib.reload(paths)
        importlib.reload(run)


def test_csv_path_without_sampling_rate_uses_model_name_only():
    path = run._csv_path("linear_frequency_response", "juce")
    assert path == (run.BUILD_DIR / "results" / "linear_frequency_response" / "juce.csv")


def test_csv_path_with_sampling_rate_includes_rate_in_cache_key():
    path = run._csv_path("linear_frequency_response", "juce", "96000")
    assert path == (run.BUILD_DIR / "results" / "linear_frequency_response" / "juce@96000.csv")


def test_sampling_rate_override_does_not_collide_with_default_cache_path():
    default_path = run._csv_path("self_oscillation_sustain", "mystran2012")
    override_path = run._csv_path("self_oscillation_sustain", "mystran2012", "44100")
    assert override_path != default_path
    assert default_path.name == "mystran2012.csv"
    assert override_path.name == "mystran2012@44100.csv"


def test_run_one_preserves_model_spec_for_plot_label(monkeypatch, tmp_path):
    calls = []

    def fake_run(cmd, cwd, check):
        calls.append((cmd, cwd, check))
        Path(cmd[cmd.index("--output") + 1]).write_text("csv\n", encoding="utf-8")

    monkeypatch.setattr(run, "BUILD_DIR", tmp_path)
    monkeypatch.setattr(run.subprocess, "run", fake_run)
    args = run.parse_args(["linear_frequency_response", "--models", "juce@96000", "--force"])
    plot_name, csv_path = run.run_one("linear_frequency_response", "juce@96000", args)

    assert plot_name == "juce@96000"
    assert csv_path.name == "juce@96000.csv"
    assert calls[0][0][-2:] == ["--sampling-rate", "96000"]


def test_run_one_stringifies_cli_sampling_rate(monkeypatch, tmp_path):
    calls = []

    def fake_run(cmd, cwd, check):
        calls.append((cmd, cwd, check))
        Path(cmd[cmd.index("--output") + 1]).write_text("csv\n", encoding="utf-8")

    monkeypatch.setattr(run, "BUILD_DIR", tmp_path)
    monkeypatch.setattr(run.subprocess, "run", fake_run)
    args = run.parse_args(
        [
            "linear_frequency_response",
            "--models",
            "juce",
            "--sampling-rate",
            "192000",
            "--force",
        ]
    )
    run.run_one("linear_frequency_response", "juce", args)

    assert calls[0][0][-2:] == ["--sampling-rate", "192000.0"]


def test_parse_args_uses_positional_case_name():
    args = run.parse_args(["linear_frequency_response", "--models", "spice", "juce"])
    assert args.case_name == "linear_frequency_response"
    assert args.models == ["spice", "juce"]


def test_parse_args_accepts_all_case():
    args = run.parse_args(["all", "--models", "spice", "juce"])
    assert args.case_name == "all"
    assert args.models == ["spice", "juce"]


def test_parse_args_adds_case_specific_options():
    args = run.parse_args(
        [
            "self_oscillation_sustain",
            "--models",
            "spice",
            "--cutoff",
            "1200",
            "--input-freq",
            "1000",
        ]
    )
    assert args.cutoff == 1200.0
    assert args.input_freq == 1000.0


def test_parse_args_accepts_plot_output():
    args = run.parse_args(
        [
            "nonlinear_drive_sweep",
            "--models",
            "spice",
            "zavalishin2012",
            "--plot-output",
            "out/custom_figure.png",
        ]
    )
    assert args.plot_output.name == "custom_figure.png"


def test_parse_args_rejects_removed_no_caption_option():
    with pytest.raises(SystemExit):
        run.parse_args(
            [
                "nonlinear_drive_sweep",
                "--models",
                "spice",
                "zavalishin2012",
                "--no-caption",
            ]
        )


def test_main_rejects_unknown_describe_case(monkeypatch):
    monkeypatch.setattr(
        run,
        "parse_args",
        lambda argv=None: run._build_parser().parse_args(["--describe-case", "not_a_case"]),
    )
    with pytest.raises(SystemExit, match="Case Not Found: 'not_a_case'"):
        run.main()


def test_main_runs_case_and_invokes_plot_backend(monkeypatch, tmp_path):
    calls = []
    csv_a = tmp_path / "a.csv"
    csv_b = tmp_path / "b.csv"

    plot_output = tmp_path / "custom.png"

    def fake_obtain_csv(case_name, model_spec, args):
        if model_spec == "spice":
            return model_spec, csv_a, csv_a
        if model_spec == "zavalishin2012":
            return model_spec, csv_b, csv_b
        raise AssertionError(f"unexpected model: {model_spec}")

    def fake_subprocess_run(cmd, cwd, check):
        calls.append((cmd, cwd, check))
        Path(cmd[-1]).write_text("figure", encoding="utf-8")

    monkeypatch.setattr(run, "BUILD_DIR", tmp_path)
    monkeypatch.setattr(run, "_obtain_csv", fake_obtain_csv)
    monkeypatch.setattr(run.subprocess, "run", fake_subprocess_run)
    monkeypatch.setattr(
        run,
        "parse_args",
        lambda argv=None: run._build_parser().parse_args(
            [
                "nonlinear_harmonic_spectra",
                "--models",
                "spice",
                "zavalishin2012",
                "--plot-output",
                str(plot_output),
            ]
        ),
    )

    rc = run.main()
    assert rc == 0
    assert len(calls) == 1
    cmd, cwd, check = calls[0]
    assert check is True
    assert cwd == run.ROOT_DIR
    assert cmd[:4] == [run.sys.executable, "-m", "testbench.plot", "nonlinear_harmonic_spectra"]
    assert "--input" in cmd
    assert str(csv_a) in cmd and str(csv_b) in cmd
    assert "--models" in cmd
    assert "spice" in cmd and "zavalishin2012" in cmd
    # Rendered to a sibling and renamed, so a shared --plot-output is never half-written.
    assert cmd[-2] == "--output"
    assert cmd[-1] != str(plot_output) and cmd[-1].endswith(".png")
    assert plot_output.read_text(encoding="utf-8") == "figure"
    assert sorted(p.name for p in tmp_path.glob("*.png")) == ["custom.png"]


def test_main_runs_all_cases(monkeypatch, tmp_path):
    calls = []

    monkeypatch.setattr(run, "BUILD_DIR", tmp_path)
    monkeypatch.setattr(
        run,
        "_obtain_csv",
        lambda case_name, model_spec, args: (
            model_spec,
            tmp_path / f"{case_name}_{model_spec}.csv",
            tmp_path / f"{case_name}_{model_spec}.snapshot",
        ),
    )
    monkeypatch.setattr(
        run.subprocess, "run", lambda cmd, cwd, check: calls.append((cmd, cwd, check))
    )
    monkeypatch.setattr(
        run,
        "parse_args",
        lambda argv=None: run._build_parser().parse_args(["all", "--models", "spice", "juce"]),
    )

    rc = run.main()

    assert rc == 0
    assert len(calls) == len(run.ALL_CASES)
    invoked_cases = [call[0][3] for call in calls]
    assert invoked_cases == list(run.ALL_CASES)


def test_main_prints_all_case_summary(monkeypatch):
    monkeypatch.setattr(run, "_run_case", lambda case_name, args: None)
    monkeypatch.setattr(
        run,
        "parse_args",
        lambda argv=None: run._build_parser().parse_args(["all", "--models", "spice", "juce"]),
    )

    stdout = io.StringIO()
    with redirect_stdout(stdout):
        rc = run.main()

    output = stdout.getvalue()
    assert rc == 0
    assert "All-case summary" in output
    assert f"Succeeded: {len(run.ALL_CASES)}/{len(run.ALL_CASES)}" in output
    assert "Failed: 0" in output


def test_main_returns_nonzero_and_lists_failed_cases_for_all(monkeypatch):
    def fake_run_case(case_name, args):
        if case_name == "linear_cutoff_accuracy":
            raise run.subprocess.CalledProcessError(1, ["plot", case_name])

    monkeypatch.setattr(run, "_run_case", fake_run_case)
    monkeypatch.setattr(
        run,
        "parse_args",
        lambda argv=None: run._build_parser().parse_args(["all", "--models", "spice", "juce"]),
    )

    stdout = io.StringIO()
    with redirect_stdout(stdout):
        rc = run.main()

    output = stdout.getvalue()
    assert rc == 1
    assert "All-case summary" in output
    assert "linear_cutoff_accuracy" in output
    assert "Failed: 1/" in output


def test_main_rejects_plot_output_with_all(monkeypatch):
    monkeypatch.setattr(
        run,
        "parse_args",
        lambda argv=None: run._build_parser().parse_args(
            ["all", "--models", "spice", "juce", "--plot-output", "out.png"]
        ),
    )

    with pytest.raises(SystemExit, match="--plot-output cannot be used with 'all'"):
        run.main()
