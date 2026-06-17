# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Entry point for the plot front-end.  Loads a plot case module by name and delegates to its run() function."""

import argparse
import importlib
import os
import sys
from pathlib import Path

from testbench.paths import BUILD_DIR, ROOT_DIR


def _configure_matplotlib_backend(argv):
    """Default to the non-interactive Agg backend unless --show was requested."""
    if "--show" not in argv:
        os.environ.setdefault("MPLBACKEND", "Agg")

        # Force the backend before any case module can import pyplot.
        import matplotlib

        matplotlib.use("Agg", force=True)


def load_case_module(case_name):
    if "." in case_name:
        return importlib.import_module(case_name)
    module_name = f"testbench.plot.case_{case_name}"
    return importlib.import_module(module_name)


def list_cases():
    cases_dir = Path(__file__).parent
    for p in sorted(cases_dir.glob("case_*.py")):
        print(p.stem.removeprefix("case_"))


def parse_args():
    parser = argparse.ArgumentParser(description="Plot frontend")
    parser.add_argument("case_name", nargs="?", help="plot case name or fully qualified module name")
    parser.add_argument("--list", action="store_true", help="List available plot cases")
    return parser.parse_known_args()


def main():
    try:
        _configure_matplotlib_backend(sys.argv[1:])
        args, remaining = parse_args()

        if args.list:
            list_cases()
            return 0

        if not args.case_name:
            parser = argparse.ArgumentParser(
                prog=Path(sys.argv[0]).name, description="Plot frontend"
            )
            parser.add_argument("case_name", nargs="?", help="plot case name or fully qualified module name")
            parser.add_argument("--list", action="store_true", help="List available plot cases")
            parser.print_usage(sys.stderr)
            print(
                "error: case_name is required (use --list to see available cases)", file=sys.stderr
            )
            return 1

        case_module = load_case_module(args.case_name)

        case_parser = argparse.ArgumentParser(
            prog=f"{Path(sys.argv[0]).name} {args.case_name}",
            description=f"Plot case: {args.case_name}",
        )
        case_module.add_arguments(case_parser)
        case_args = case_parser.parse_args(remaining)

        case_module.run(case_args, ROOT_DIR, BUILD_DIR)
        return 0
    except KeyboardInterrupt:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
