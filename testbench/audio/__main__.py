"""Entry point: testbench-audio <case_name> [--models ...] [--force]"""

import argparse
from testbench.audio import BUILD_DIR, ROOT_DIR
from testbench.audio import case_nonlinear_cutoff_sweep
from testbench.audio import case_nonlinear_drive_sweep

_CASES = {
    "nonlinear_drive_sweep": case_nonlinear_drive_sweep,
    "nonlinear_cutoff_sweep": case_nonlinear_cutoff_sweep,
}


def parse_args():
    parser = argparse.ArgumentParser(description="Generate WAV audio demos")
    parser.add_argument("case_name", choices=sorted(_CASES.keys()), help="audio demo case")
    parser.add_argument("--models", nargs="+", default=None, help="model name(s)")
    parser.add_argument(
        "--sampling-rate",
        type=float,
        default=None,
        help="override sampling rate for generated CSV/WAV",
    )
    parser.add_argument("--force", action="store_true", help="regenerate even if outputs exist")
    return parser.parse_args()


def main():
    try:
        args = parse_args()
        case_mod = _CASES[args.case_name]
        models = args.models or case_mod.default_model_names()
        case_mod.generate_many(
            models, BUILD_DIR, ROOT_DIR, force=args.force, sampling_rate=args.sampling_rate
        )
        return 0
    except KeyboardInterrupt:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
