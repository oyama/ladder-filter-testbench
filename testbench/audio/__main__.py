# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Entry point: testbench-audio <case_name-or-module> [--models ...] [--force]"""

import argparse
import importlib
import sys
from pathlib import Path

from testbench.audio import BUILD_DIR, ROOT_DIR
from testbench.audio import case_nonlinear_cutoff_sweep
from testbench.audio import case_nonlinear_drive_sweep

_CASES = {
    "nonlinear_drive_sweep": case_nonlinear_drive_sweep,
    "nonlinear_cutoff_sweep": case_nonlinear_cutoff_sweep,
}


def load_case_module(case_name: str):
    if "." in case_name:
        return importlib.import_module(case_name)
    return _CASES[case_name]


def parse_args():
    parser = argparse.ArgumentParser(description="Generate WAV audio demos")
    parser.add_argument(
        "case_name",
        nargs="?",
        help="audio demo case name or fully qualified module name",
    )
    parser.add_argument("--models", nargs="+", default=None, help="model name(s)")
    parser.add_argument(
        "--sampling-rate",
        type=float,
        default=None,
        help="override sampling rate for generated CSV/WAV",
    )
    parser.add_argument("--force", action="store_true", help="regenerate even if outputs exist")
    parser.add_argument("--list", action="store_true", help="list built-in audio cases")
    return parser.parse_args()


def main():
    try:
        args = parse_args()
        if args.list:
            for name in sorted(_CASES):
                print(name)
            return 0
        if not args.case_name:
            parser = argparse.ArgumentParser(
                prog=Path(sys.argv[0]).name,
                description="Generate WAV audio demos",
            )
            parser.add_argument(
                "case_name",
                nargs="?",
                help="audio demo case name or fully qualified module name",
            )
            parser.add_argument("--list", action="store_true", help="list built-in audio cases")
            parser.print_usage(sys.stderr)
            print(
                "error: case_name is required (use --list to see available cases)",
                file=sys.stderr,
            )
            return 1
        case_mod = load_case_module(args.case_name)
        models = args.models or case_mod.default_model_names()
        case_mod.generate_many(
            models, BUILD_DIR, ROOT_DIR, force=args.force, sampling_rate=args.sampling_rate
        )
        return 0
    except KeyboardInterrupt:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
