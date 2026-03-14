"""Tests for testbench/spice/__main__.py — replace_assignments."""

import pytest

from testbench.spice.__main__ import replace_assignments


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
