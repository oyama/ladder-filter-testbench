# SPDX-License-Identifier: MIT
"""Report tables list every model that has results, including name@rate ones."""

import numpy as np
import pandas as pd

from testbench import report
from testbench.plot import sort_model_names


def test_report_table_tolerates_models_with_different_metric_sets():
    rows = {"a": {"H2": 1.0, "H3": 2.0}, "b@44100": {"H2": 3.0}, "c": {"H2": 1.0, "H4": 5.0}}
    labels = list(dict.fromkeys(label for row in rows.values() for label in row))
    table = report._md_table_rows(rows, labels, sort_model_names(rows))
    assert "| Model | H2 | H3 | H4 |" in table
    assert "| b@44100 | 3.000 | n/a | n/a |" in table


def test_sort_model_names_places_suffixed_after_plain_and_unknown_last():
    names = ["zzz_unknown", "teensy@44100", "huovilainen2004", "teensy", "spice"]
    assert sort_model_names(names) == [
        "spice",
        "huovilainen2004",
        "teensy",
        "teensy@44100",
        "zzz_unknown",
    ]


def _write_sustain_csv(path, fs):
    t = np.arange(int(fs)) / fs
    pd.DataFrame(
        {"sampling_rate": fs, "time_s": t, "output_v": 0.01 * np.sin(2 * np.pi * 1000.0 * t)}
    ).to_csv(path, index=False)


def test_report_lists_rate_suffixed_models(tmp_path):
    results = tmp_path / "results" / "self_oscillation_sustain"
    results.mkdir(parents=True)
    _write_sustain_csv(results / "spice.csv", 8000.0)
    _write_sustain_csv(results / "teensy@44100.csv", 8000.0)

    text = report.generate_report(tmp_path)

    assert "| teensy@44100 |" in text
    assert "| spice |" in text


def test_report_warns_when_only_suffixed_spice_reference_exists(tmp_path, capsys):
    results = tmp_path / "results" / "self_oscillation_sustain"
    results.mkdir(parents=True)
    _write_sustain_csv(results / "spice@96000.csv", 8000.0)

    report.generate_report(tmp_path)

    assert "only rate-suffixed SPICE results found" in capsys.readouterr().err
