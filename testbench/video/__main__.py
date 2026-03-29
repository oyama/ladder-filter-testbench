"""Entry point for assembling captioned demo videos from generated WAVs."""

from __future__ import annotations

import argparse
import sys

from testbench.video import case_nonlinear_cutoff_sweep
from testbench.video import case_nonlinear_drive_sweep
from testbench.video import case_structure_ablation_cutoff_sweep
from testbench.video import case_structure_ablation_drive_sweep

_CASES = {
    "nonlinear_drive_sweep": case_nonlinear_drive_sweep,
    "nonlinear_cutoff_sweep": case_nonlinear_cutoff_sweep,
    "structure_ablation_drive_sweep": case_structure_ablation_drive_sweep,
    "structure_ablation_cutoff_sweep": case_structure_ablation_cutoff_sweep,
}


def parse_args(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description="Assemble captioned testbench demo videos")
    parser.add_argument("case_name", choices=sorted(_CASES.keys()), help="video case")
    return parser.parse_known_args(argv)


def main(argv: list[str] | None = None) -> int:
    try:
        args, remaining = parse_args(argv)
        case_mod = _CASES[args.case_name]
        old_argv = sys.argv
        try:
            sys.argv = [f"{old_argv[0]} {args.case_name}", *remaining]
            return int(case_mod.main())
        finally:
            sys.argv = old_argv
    except KeyboardInterrupt:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
