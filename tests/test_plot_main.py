# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Tests for testbench/plot/__main__.py backend selection."""

import os

from testbench.plot.__main__ import _configure_matplotlib_backend


def test_configure_matplotlib_backend_defaults_to_agg_when_not_show(monkeypatch):
    monkeypatch.delenv("MPLBACKEND", raising=False)
    _configure_matplotlib_backend(["linear_cutoff_accuracy"])
    assert os.environ["MPLBACKEND"] == "Agg"


def test_configure_matplotlib_backend_preserves_interactive_mode_with_show(monkeypatch):
    monkeypatch.delenv("MPLBACKEND", raising=False)
    _configure_matplotlib_backend(["linear_cutoff_accuracy", "--show"])
    assert "MPLBACKEND" not in os.environ
