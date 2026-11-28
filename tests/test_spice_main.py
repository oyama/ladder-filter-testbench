# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Tests for testbench/spice/__main__.py."""

from pathlib import Path

import pytest

from testbench.spice import __main__ as spice_main
from testbench.spice.__main__ import ngspice_error_line, replace_assignments


CIRCUIT = """\
.param freq = 1000
.param amp = 0.1
.control
set steps = 100
.endc
"""


class TestReplaceAssignments:
    def test_replace_circuit_param(self):
        result = replace_assignments(CIRCUIT, {"freq": "2000"}, {})
        assert ".param freq = 2000" in result
        assert ".param amp = 0.1" in result  # unchanged

    def test_replace_control_param(self):
        result = replace_assignments(CIRCUIT, {}, {"steps": "200"})
        assert "set steps = 200" in result

    def test_replace_multiple_params(self):
        result = replace_assignments(CIRCUIT, {"freq": "500", "amp": "0.5"}, {})
        assert ".param freq = 500" in result
        assert ".param amp = 0.5" in result

    def test_missing_circuit_param_raises(self):
        with pytest.raises(ValueError, match=r"\.param missing"):
            replace_assignments(CIRCUIT, {"missing": "1"}, {})

    def test_missing_control_param_raises(self):
        with pytest.raises(ValueError, match=r"set missing"):
            replace_assignments(CIRCUIT, {}, {"missing": "1"})

    def test_original_text_unchanged(self):
        original = CIRCUIT
        replace_assignments(CIRCUIT, {"freq": "9999"}, {})
        assert CIRCUIT == original  # replace_assignments must not mutate the input


def test_main_uses_job_progress_bar(monkeypatch, tmp_path):
    events = []

    class DummyColumn:
        def __init__(self, *args, **kwargs):
            pass

    class DummyProgress:
        def __init__(self, *args, **kwargs):
            events.append(("init", len(args), kwargs.get("transient")))

        def __enter__(self):
            events.append(("enter",))
            return self

        def __exit__(self, exc_type, exc, tb):
            events.append(("exit",))

        def add_task(self, description, total, current_job=""):
            events.append(("add_task", description, total, current_job))
            return 7

        def update(self, task_id, advance=0, current_job=None):
            events.append(("update", task_id, advance, current_job))

    case_module = type("CaseModule", (), {})()
    case_module.add_arguments = lambda parser: None
    case_module.build_jobs = lambda args, root_dir, build_dir: [
        {
            "job_name": "job_a",
            "circuit_file": tmp_path / "template.cir",
            "generated_circuit_file": tmp_path / "job_a.generated.cir",
            "wrdata_file": tmp_path / "job_a.wrdata.txt",
        },
        {
            "job_name": "job_b",
            "circuit_file": tmp_path / "template.cir",
            "generated_circuit_file": tmp_path / "job_b.generated.cir",
            "wrdata_file": tmp_path / "job_b.wrdata.txt",
        },
    ]
    case_module.get_normalized_csv_path = lambda args, root_dir, build_dir: tmp_path / "out.csv"
    case_module.normalize_rows = lambda job: [{"value": job["job_name"]}]
    case_module.get_csv_fieldnames = lambda: ["value"]

    template = tmp_path / "template.cir"
    template.write_text(".param freq = 1000\n.control\nset steps = 100\n.endc\n", encoding="utf-8")

    monkeypatch.setattr(
        spice_main,
        "parse_args",
        lambda: (
            type(
                "Args",
                (),
                {
                    "list": False,
                    "case_name": "linear_frequency_response",
                    "output": None,
                    "append": False,
                    "bjt_model": None,
                },
            )(),
            [],
        ),
    )
    monkeypatch.setattr(spice_main, "ensure_dirs", lambda bjt_model=None: None)
    monkeypatch.setattr(spice_main, "load_case_module", lambda case_name: case_module)

    def fake_run_ngspice(circuit_file):
        wrdata_file = tmp_path / f"{Path(circuit_file).stem.removesuffix('.generated')}.wrdata.txt"
        wrdata_file.write_text("0 0\n", encoding="utf-8")
        return type("Result", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    monkeypatch.setattr(spice_main, "run_ngspice", fake_run_ngspice)
    monkeypatch.setattr(
        spice_main, "append_rows_to_csv", lambda csv_file, fieldnames, rows: csv_file.touch()
    )
    monkeypatch.setattr(spice_main, "Progress", DummyProgress)
    monkeypatch.setattr(spice_main, "SpinnerColumn", DummyColumn)
    monkeypatch.setattr(spice_main, "TextColumn", DummyColumn)
    monkeypatch.setattr(spice_main, "BarColumn", DummyColumn)
    monkeypatch.setattr(spice_main, "MofNCompleteColumn", DummyColumn)
    monkeypatch.setattr(spice_main, "TimeElapsedColumn", DummyColumn)
    monkeypatch.setattr(spice_main, "TimeRemainingColumn", DummyColumn)

    rc = spice_main._main()

    assert rc == 0
    assert events[0] == ("init", 7, False)
    assert ("add_task", "ngspice linear_frequency_response", 2, "") in events
    assert ("update", 7, 0, "job_a") in events
    assert ("update", 7, 0, "job_b") in events
    assert events.count(("update", 7, 1, None)) == 2


class TestNgspiceErrorLine:
    def test_clean_output_returns_none(self):
        assert ngspice_error_line("Note: simulation done\n", "") is None

    def test_detects_timestep_too_small(self):
        line = ngspice_error_line("doAnalyses: Timestep too small; time = 1e-12\n", "")
        assert line is not None
        assert "Timestep too small" in line

    def test_detects_singular_matrix_in_stderr(self):
        line = ngspice_error_line("", "Error: singular matrix: check nodes\n")
        assert line is not None
        assert "singular matrix" in line

    def test_is_case_insensitive(self):
        assert ngspice_error_line("FATAL ERROR\n", "") is not None

    def test_handles_none_streams(self):
        assert ngspice_error_line(None, None) is None
