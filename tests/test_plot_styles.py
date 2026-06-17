# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Tests for model-spec-aware plot styles and metric ordering."""

from testbench.plot import print_metrics
from testbench.plot.styles import get_model_style


def test_get_model_style_reuses_base_style_for_sampling_rate_variant():
    style = get_model_style("juce@96000")
    assert style["label"] == "JUCE @96000"


def test_print_metrics_includes_sampling_rate_variants(capsys):
    print_metrics(
        "case",
        "desc",
        {
            "juce@96000": {"RMSE": 2.0},
            "juce": {"RMSE": 1.0},
        },
    )
    out = capsys.readouterr().out
    assert "juce" in out
    assert "juce@96000" in out
    assert out.index("juce\n" if "juce\n" in out else "juce ") < out.index("juce@")
