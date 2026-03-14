"""Entry point: python -m testbench.audio [--models ...] [--force]"""

import argparse
from testbench.audio import BUILD_DIR, ROOT_DIR
from testbench.audio import case_nonlinear_harmonic_evolution as case_mod


def parse_args():
    parser = argparse.ArgumentParser(description="Generate WAV audio demos")
    parser.add_argument("--models", nargs="+", default=None, help="model name(s)")
    parser.add_argument("--force", action="store_true", help="regenerate even if outputs exist")
    return parser.parse_args()


def main():
    args = parse_args()
    models = args.models or case_mod.default_model_names()
    for model_name in models:
        case_mod.generate(model_name, BUILD_DIR, ROOT_DIR, force=args.force)


if __name__ == "__main__":
    raise SystemExit(main())
