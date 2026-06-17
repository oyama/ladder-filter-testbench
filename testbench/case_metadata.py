# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Shared case metadata used by Python entrypoints.

The source of truth is ``src/case_definitions.inc`` so Python and C++ stay in
sync for case names and supported CLI overrides.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
CASE_DEFINITIONS_FILE = ROOT_DIR / "src" / "case_definitions.inc"

OPTION_SPECS = {
    "sampling_rate": ("--sampling-rate", {"type": float, "metavar": "HZ"}),
    "resonance_k": ("--resonance-k", {"type": float}),
    "input_amp": ("--input-amp", {"type": float}),
    "cutoff": ("--cutoff", {"type": float}),
    "cutoff_start": ("--cutoff-start", {"type": float}),
    "cutoff_end": ("--cutoff-end", {"type": float}),
    "steps_per_octave": ("--steps-per-octave", {"type": int}),
    "f_start": ("--f-start", {"type": float}),
    "f_end": ("--f-end", {"type": float}),
    "input_freq": ("--input-freq", {"type": float}),
    "record_cycles": ("--record-cycles", {"type": int}),
    "n_amps": ("--n-amps", {"type": int}),
    "input_csv": ("--input-csv", {}),
    "duration": ("--duration", {"type": float}),
}


@dataclass(frozen=True)
class CaseMetadata:
    name: str
    namespace: str
    option_ids: tuple[str, ...]


def _parse_case_definitions() -> tuple[CaseMetadata, ...]:
    cases = []
    for raw_line in CASE_DEFINITIONS_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        prefix = "TESTBENCH_CASE("
        if not line.startswith(prefix) or not line.endswith(")"):
            raise ValueError(f"Malformed case metadata line: {raw_line}")
        tokens = [token.strip() for token in line[len(prefix) : -1].split(",")]
        if len(tokens) < 2:
            raise ValueError(f"Malformed case metadata line: {raw_line}")
        name, namespace, *option_ids = tokens
        unknown = [option_id for option_id in option_ids if option_id not in OPTION_SPECS]
        if unknown:
            raise ValueError(f"Unknown option ids for {name}: {', '.join(unknown)}")
        cases.append(CaseMetadata(name=name, namespace=namespace, option_ids=tuple(option_ids)))
    return tuple(cases)


CASE_METADATA = _parse_case_definitions()
CASE_NAMES = tuple(case.name for case in CASE_METADATA)
CASE_OPTIONS = {
    case.name: tuple(OPTION_SPECS[option_id] for option_id in case.option_ids)
    for case in CASE_METADATA
}
