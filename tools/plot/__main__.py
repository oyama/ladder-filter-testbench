import argparse
import importlib
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BUILD_DIR = ROOT_DIR / "build"


def load_case_module(case_name):
    module_name = f"tools.plot.case_{case_name}"
    return importlib.import_module(module_name)


def parse_args():
    parser = argparse.ArgumentParser(description="Plot frontend")
    parser.add_argument("--case", required=True, help="plot case name")
    return parser.parse_known_args()


def main():
    args, remaining = parse_args()

    case_module = load_case_module(args.case)

    case_parser = argparse.ArgumentParser(
        prog=f"{Path(sys.argv[0]).name} --case {args.case}",
        description=f"Plot case: {args.case}",
    )
    case_module.add_arguments(case_parser)
    case_args = case_parser.parse_args(remaining)

    case_module.run(case_args, ROOT_DIR, BUILD_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
