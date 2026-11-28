# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Shared case metadata used by Python entrypoints.

The source of truth is ``src/case_definitions.inc`` so Python and C++ stay in
sync for case names and supported CLI overrides.
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
CASE_DEFINITIONS_FILE = ROOT_DIR / "src" / "case_definitions.inc"



# argparse's plain float/int accept "nan", "inf", zero and negatives. The C++
# backend treats 0 as "flag not given", so such values would silently run the
# default experiment. These converters mirror the C++ CLI's validation.
def finite_float(text):
    value = float(text)
    if not math.isfinite(value):
        raise argparse.ArgumentTypeError(f"must be finite, got {text!r}")
    return value


def positive_float(text):
    value = finite_float(text)
    if value <= 0.0:
        raise argparse.ArgumentTypeError(f"must be > 0, got {text!r}")
    return value


def positive_int(text):
    value = int(text)
    if value <= 0:
        raise argparse.ArgumentTypeError(f"must be > 0, got {text!r}")
    return value


OPTION_SPECS = {
    "sampling_rate": ("--sampling-rate", {"type": positive_float, "metavar": "HZ"}),
    "resonance_k": ("--resonance-k", {"type": finite_float}),
    "input_amp": ("--input-amp", {"type": finite_float}),
    "cutoff": ("--cutoff", {"type": positive_float}),
    "cutoff_start": ("--cutoff-start", {"type": positive_float}),
    "cutoff_end": ("--cutoff-end", {"type": positive_float}),
    "steps_per_octave": ("--steps-per-octave", {"type": positive_int}),
    "f_start": ("--f-start", {"type": positive_float}),
    "f_end": ("--f-end", {"type": positive_float}),
    "input_freq": ("--input-freq", {"type": positive_float}),
    "record_cycles": ("--record-cycles", {"type": positive_int}),
    "n_amps": ("--n-amps", {"type": positive_int}),
    "input_csv": ("--input-csv", {}),
    "duration": ("--duration", {"type": positive_float}),
}


@dataclass(frozen=True)
class CaseMetadata:
    name: str
    namespace: str
    option_ids: tuple[str, ...]
    experimental: bool = False


# (macro prefix, experimental). Experimental cases are dispatchable by name but
# are left out of `--list` and of `testbench-run all`: their Python backends live
# under testbench/experimental/, not testbench/spice/ and testbench/plot/.
_CASE_MACROS = (
    ("TESTBENCH_EXPERIMENTAL_CASE(", True),
    ("TESTBENCH_CASE(", False),
)


def _parse_case_definitions() -> tuple[CaseMetadata, ...]:
    cases = []
    for raw_line in CASE_DEFINITIONS_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        for prefix, experimental in _CASE_MACROS:
            if line.startswith(prefix):
                break
        else:
            raise ValueError(f"Malformed case metadata line: {raw_line}")
        if not line.endswith(")"):
            raise ValueError(f"Malformed case metadata line: {raw_line}")
        tokens = [token.strip() for token in line[len(prefix) : -1].split(",")]
        if len(tokens) < 2:
            raise ValueError(f"Malformed case metadata line: {raw_line}")
        name, namespace, *option_ids = tokens
        unknown = [option_id for option_id in option_ids if option_id not in OPTION_SPECS]
        if unknown:
            raise ValueError(f"Unknown option ids for {name}: {', '.join(unknown)}")
        cases.append(
            CaseMetadata(
                name=name,
                namespace=namespace,
                option_ids=tuple(option_ids),
                experimental=experimental,
            )
        )
    return tuple(cases)


CASE_METADATA = _parse_case_definitions()
CASE_NAMES = tuple(case.name for case in CASE_METADATA)
STABLE_CASE_NAMES = tuple(case.name for case in CASE_METADATA if not case.experimental)
CASE_OPTIONS = {
    case.name: tuple(OPTION_SPECS[option_id] for option_id in case.option_ids)
    for case in CASE_METADATA
}
