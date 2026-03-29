"""Tests for testbench/run.py cache-path behavior."""

from testbench import run


def test_csv_path_without_sampling_rate_uses_model_name_only():
    path = run._csv_path("linear_frequency_response", "zavalishin2012")
    assert path == (
        run.BUILD_DIR / "results" / "linear_frequency_response" / "zavalishin2012.csv"
    )


def test_csv_path_with_sampling_rate_includes_rate_in_cache_key():
    path = run._csv_path("linear_frequency_response", "zavalishin2012", "96000")
    assert path == (
        run.BUILD_DIR
        / "results"
        / "linear_frequency_response"
        / "zavalishin2012@96000.csv"
    )


def test_sampling_rate_override_does_not_collide_with_default_cache_path():
    default_path = run._csv_path("self_oscillation_sustain", "mystran2012")
    override_path = run._csv_path(
        "self_oscillation_sustain", "mystran2012", "44100"
    )
    assert override_path != default_path
    assert default_path.name == "mystran2012.csv"
    assert override_path.name == "mystran2012@44100.csv"


def test_run_one_preserves_model_spec_for_plot_label(monkeypatch):
    calls = []

    def fake_run(cmd, cwd, check):
        calls.append((cmd, cwd, check))

    monkeypatch.setattr(run.subprocess, "run", fake_run)
    args = run.parse_args(
        ["linear_frequency_response", "--models", "zavalishin2012@96000", "--force"]
    )
    plot_name, csv_path = run.run_one(
        "linear_frequency_response", "zavalishin2012@96000", args
    )

    assert plot_name == "zavalishin2012@96000"
    assert csv_path.name == "zavalishin2012@96000.csv"
    assert calls[0][0][-2:] == ["--sampling-rate", "96000"]


def test_run_one_stringifies_cli_sampling_rate(monkeypatch):
    calls = []

    def fake_run(cmd, cwd, check):
        calls.append((cmd, cwd, check))

    monkeypatch.setattr(run.subprocess, "run", fake_run)
    args = run.parse_args(
        [
            "linear_frequency_response",
            "--models",
            "zavalishin2012",
            "--sampling-rate",
            "192000",
            "--force",
        ]
    )
    run.run_one("linear_frequency_response", "zavalishin2012", args)

    assert calls[0][0][-2:] == ["--sampling-rate", "192000.0"]


def test_parse_args_uses_positional_case_name():
    args = run.parse_args(
        ["linear_frequency_response", "--models", "spice", "zavalishin2012"]
    )
    assert args.case_name == "linear_frequency_response"
    assert args.models == ["spice", "zavalishin2012"]


def test_parse_args_adds_case_specific_options():
    args = run.parse_args(
        [
            "self_oscillation_sustain",
            "--models",
            "spice",
            "--cutoff-hz",
            "1200",
            "--input-freq",
            "1000",
        ]
    )
    assert args.cutoff_hz == 1200.0
    assert args.input_freq == 1000.0


def test_parse_args_accepts_plot_output():
    args = run.parse_args(
        [
            "nonlinear_harmonic_evolution",
            "--models",
            "spice",
            "zavalishin2012",
            "--plot-output",
            "out/custom_figure.png",
        ]
    )
    assert args.plot_output.name == "custom_figure.png"


def test_parse_args_accepts_no_caption():
    args = run.parse_args(
        [
            "nonlinear_harmonic_evolution",
            "--models",
            "spice",
            "zavalishin2012",
            "--no-caption",
        ]
    )
    assert args.no_caption is True
