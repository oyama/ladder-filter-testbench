# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Tests for testbench/spice/__init__.py — resample_signal and read_wrdata_rows."""

import os

import numpy as np
import pytest

from testbench.spice import read_wrdata_rows, resample_signal, spice_tmp_dir


class TestResampleSignal:
    def test_exact_grid(self):
        t = np.array([0.0, 1.0, 2.0, 3.0])
        v = np.array([0.0, 1.0, 4.0, 9.0])
        np.testing.assert_allclose(resample_signal(t, v, t), v)

    def test_midpoint_interpolation(self):
        t = np.array([0.0, 2.0, 4.0])
        v = np.array([0.0, 2.0, 4.0])
        result = resample_signal(t, v, np.array([1.0, 3.0]))
        np.testing.assert_allclose(result, [1.0, 3.0])

    def test_clamp_below_range(self):
        t = np.array([1.0, 2.0, 3.0])
        v = np.array([10.0, 20.0, 30.0])
        result = resample_signal(t, v, np.array([0.0]))
        assert result[0] == pytest.approx(10.0)

    def test_clamp_above_range(self):
        t = np.array([1.0, 2.0, 3.0])
        v = np.array([10.0, 20.0, 30.0])
        result = resample_signal(t, v, np.array([5.0]))
        assert result[0] == pytest.approx(30.0)

    def test_empty_raises(self):
        with pytest.raises(ValueError, match="No transient"):
            resample_signal(np.array([]), np.array([]), np.array([1.0]))


class TestReadWrdataRows:
    def test_basic_two_column(self, tmp_path):
        f = tmp_path / "out.data"
        f.write_text("0.0 1.0\n1e-6 2.0\n2e-6 3.0\n")
        arr = read_wrdata_rows(f, 2)
        assert arr.shape == (3, 2)
        np.testing.assert_allclose(arr[:, 0], [0.0, 1e-6, 2e-6])
        np.testing.assert_allclose(arr[:, 1], [1.0, 2.0, 3.0])

    def test_strips_trailing_underscore(self, tmp_path):
        f = tmp_path / "out.data"
        f.write_text("1.0_ 2.5_\n")
        arr = read_wrdata_rows(f, 2)
        np.testing.assert_allclose(arr[0], [1.0, 2.5])

    def test_skips_blank_lines(self, tmp_path):
        f = tmp_path / "out.data"
        f.write_text("\n1.0 2.0\n\n3.0 4.0\n")
        arr = read_wrdata_rows(f, 2)
        assert arr.shape == (2, 2)

    def test_skips_non_numeric_header(self, tmp_path):
        f = tmp_path / "out.data"
        f.write_text("Index v(out)\n0.0 1.0\n")
        arr = read_wrdata_rows(f, 2)
        assert arr.shape == (1, 2)

    def test_wrong_column_count_raises(self, tmp_path):
        f = tmp_path / "out.data"
        f.write_text("1.0 2.0 3.0\n")
        with pytest.raises(ValueError):
            read_wrdata_rows(f, 2)

    def test_no_numeric_rows_raises(self, tmp_path):
        f = tmp_path / "out.data"
        f.write_text("header only\nno numbers here\n")
        with pytest.raises(ValueError, match="No numeric rows"):
            read_wrdata_rows(f, 2)


class TestSpiceTmpDir:
    def test_is_per_process(self):
        d = spice_tmp_dir("build")
        assert d.name == f"run-{os.getpid()}"

    def test_under_build_tmp_spice(self):
        d = spice_tmp_dir("build")
        assert d.parent.name == "spice"
        assert d.parent.parent.name == "tmp"

    def test_accepts_path_like(self, tmp_path):
        d = spice_tmp_dir(tmp_path)
        assert str(d).startswith(str(tmp_path))
