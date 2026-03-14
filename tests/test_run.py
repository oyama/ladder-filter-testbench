"""Tests for testbench/run.py cache-path behavior."""

from testbench import run


def test_csv_path_without_sampling_rate_uses_model_name_only():
    path = run._csv_path("linear_frequency_response", "juce")
    assert path == (
        run.BUILD_DIR / "results" / "linear_frequency_response" / "juce.csv"
    )


def test_csv_path_with_sampling_rate_includes_rate_in_cache_key():
    path = run._csv_path("linear_frequency_response", "juce", "96000")
    assert path == (
        run.BUILD_DIR
        / "results"
        / "linear_frequency_response"
        / "juce@96000.csv"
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
    plot_name, csv_path = run.run_one(
        "linear_frequency_response", "juce@96000", force=True
    )

    assert plot_name == "juce@96000"
    assert csv_path.name == "juce@96000.csv"
    assert calls[0][0][-2:] == ["--sampling-rate", "96000"]
