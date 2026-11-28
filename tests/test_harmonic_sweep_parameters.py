# SPDX-License-Identifier: MIT
"""The harmonic-spectra analysis must deconvolve with the sweep that was played."""

import argparse

import numpy as np
import pandas as pd
import pytest

from testbench import report, run
from testbench.plot import case_nonlinear_harmonic_spectra as spectra_plot

CASE = "nonlinear_harmonic_spectra"


def _sweep_df(fs, duration, f_start, f_end, *, with_metadata):
    n = int(fs * duration)
    t = np.arange(n) / fs
    L = duration / np.log(f_end / f_start)
    sweep = np.sin(2.0 * np.pi * f_start * L * (np.exp(t / L) - 1.0))
    data = {"sampling_rate": fs, "num_samples": n}
    if with_metadata:
        data.update({"duration_s": duration, "f_start_hz": f_start, "f_end_hz": f_end})
    data.update({"time_s": t, "output_v": sweep})
    return pd.DataFrame(data)


def _h1_ripple_db(df, params):
    fs, duration, f_start, f_end = params
    spectra = spectra_plot._extract_harmonics(
        df["output_v"].to_numpy(dtype=np.float64), fs, duration, f_start, f_end, 10, 32768
    )
    freqs, h1_db = spectra[1]
    band = (freqs >= 200.0) & (freqs <= 1500.0)
    return float(np.ptp(h1_db[band]))


def test_non_default_sweep_is_analysed_with_its_own_parameters():
    """An identity system must show a flat H1; it only does with the right sweep."""
    fs = 96000.0
    df = _sweep_df(fs, 1.0, 20.0, 20000.0, with_metadata=True)

    params = spectra_plot._ess_params(df, "model")
    assert params == (fs, 1.0, 20.0, 20000.0)
    assert _h1_ripple_db(df, params) < 0.5

    defaults = (fs, spectra_plot._DURATION, spectra_plot._F_START, fs * 0.45)
    assert _h1_ripple_db(df, defaults) > 3.0


def test_compute_metrics_accepts_non_default_sweep():
    df = _sweep_df(96000.0, 1.0, 20.0, 20000.0, with_metadata=True)
    metrics = spectra_plot.compute_metrics({"spice": df, "model": df.copy()})
    assert metrics["model"]
    assert all(value < 1e-9 for value in metrics["model"].values())


def _record_extractor_calls(monkeypatch):
    calls = []

    def spy(output_sig, fs, duration, f0, f1, n_harmonics, window_size):
        calls.append((fs, duration, f0, f1))
        return {}

    monkeypatch.setattr(spectra_plot, "_extract_harmonics", spy)
    return calls


def test_plot_and_report_entry_points_pass_the_csv_sweep_parameters(monkeypatch, tmp_path):
    """Guards both callers against a return to the module defaults."""
    results = tmp_path / "results" / CASE
    results.mkdir(parents=True)
    df = _sweep_df(8000.0, 0.05, 50.0, 3000.0, with_metadata=True)
    df.to_csv(results / "spice.csv", index=False)
    df.to_csv(results / "juce.csv", index=False)
    expected = (8000.0, 0.05, 50.0, 3000.0)

    calls = _record_extractor_calls(monkeypatch)
    report.generate_report(tmp_path)
    assert calls and set(calls) == {expected}

    calls.clear()
    args = type("Args", (), {"input": None, "model": None, "output": None, "show": False})()
    args.input = [results / "spice.csv", results / "juce.csv"]
    args.model = ["spice", "juce"]
    args.output = tmp_path / "figure.png"
    spectra_plot.run(args, tmp_path, tmp_path)
    assert calls and set(calls) == {expected}


def test_inverse_sweep_length_follows_the_recorded_signal():
    """float32(0.01) * 48000 truncates to 479 in Python; the generator wrote 480."""
    duration = float(np.float32(0.01))
    assert int(duration * 48000.0) == 479
    ess, _ = spectra_plot._make_ess(duration, 20.0, 20000.0, 48000.0, n_samples=480)
    assert len(ess) == 480


def test_csv_holding_two_sweeps_is_rejected():
    one = _sweep_df(8000.0, 0.05, 50.0, 3000.0, with_metadata=True)
    with pytest.raises(ValueError, match="exactly one sweep"):
        spectra_plot._ess_params(pd.concat([one, one], ignore_index=True), "model")


def test_legacy_csv_with_non_default_duration_is_rejected():
    df = _sweep_df(96000.0, 1.0, 20.0, 20000.0, with_metadata=False)
    with pytest.raises(ValueError, match="regenerate it with --force"):
        spectra_plot._ess_params(df, "model")


def test_legacy_csv_with_default_length_warns_and_assumes_defaults(capsys):
    fs = 48000.0
    df = _sweep_df(fs, spectra_plot._DURATION, 20.0, fs * 0.45, with_metadata=False)

    params = spectra_plot._ess_params(df, "old_model")

    assert params == (fs, spectra_plot._DURATION, spectra_plot._F_START, fs * 0.45)
    assert "old_model has no sweep metadata" in capsys.readouterr().err


def test_spice_harmonic_sweep_with_empty_frequency_range_is_rejected(tmp_path):
    from testbench.spice import case_nonlinear_harmonic_spectra as spice_case

    parser = argparse.ArgumentParser()
    spice_case.add_arguments(parser)
    args = parser.parse_args(["--sampling-rate", "8000", "--f-start", "3600"])
    with pytest.raises(SystemExit, match="must be above --f-start"):
        spice_case.build_jobs(args, run.ROOT_DIR, tmp_path)
