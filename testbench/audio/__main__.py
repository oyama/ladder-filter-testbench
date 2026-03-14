"""Entry point: python -m testbench.audio --case <name> [--models ...] [--force]"""

import argparse
import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BUILD_DIR = ROOT_DIR / "build"


def load_case_module(case_name):
    return importlib.import_module(f"testbench.audio.case_{case_name}")


def parse_args():
    parser = argparse.ArgumentParser(description="Generate WAV audio demos")
    parser.add_argument("--case", required=True, help="test case name")
    parser.add_argument("--models", nargs="+", default=None, help="model name(s)")
    parser.add_argument("--force", action="store_true", help="regenerate even if outputs exist")
    parser.add_argument("--list", action="store_true", help="list available cases")
    return parser.parse_args()


def main():
    args = parse_args()

    if args.list:
        import pkgutil
        import testbench.audio as pkg
        for info in pkgutil.iter_modules(pkg.__path__):
            if info.name.startswith("case_"):
                print(info.name[len("case_"):])
        return

    case_mod = load_case_module(args.case)
    models = args.models or case_mod.default_model_names()
    for model_name in models:
        case_mod.generate(model_name, BUILD_DIR, ROOT_DIR, force=args.force)


if __name__ == "__main__":
    raise SystemExit(main())
