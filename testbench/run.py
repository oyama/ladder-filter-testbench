"""High-level CLI for regenerating model CSVs and plotting results.

Wraps both the C++ testbench binary and the SPICE runner behind a single
interface.  Use this when you want to regenerate one case for a selected
set of models and immediately plot the comparison.
"""

import argparse
import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT_DIR / "build"


def parse_args():
    parser = argparse.ArgumentParser(
        description="Regenerate selected models for one case and plot them."
    )
    parser.add_argument("--case", help="case name")
    parser.add_argument(
        "--model",
        dest="model",
        nargs="+",
        help="model names; optional @sampling-rate suffix is supported",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="regenerate CSVs even if cached results already exist",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list available cases and models",
    )
    return parser.parse_args()


def _split_model_spec(model_spec):
    """Split a model spec of the form ``name`` or ``name@rate`` into (name, rate_str).

    Returns (model_spec, None) when no ``@`` suffix is present.
    """
    if "@" not in model_spec:
        return model_spec, None
    model, sampling_rate = model_spec.split("@", 1)
    return model, sampling_rate


def _csv_path(case_name, model_name, sampling_rate=None):
    stem = model_name if sampling_rate is None else f"{model_name}@{sampling_rate}"
    return BUILD_DIR / "results" / case_name / f"{stem}.csv"


def _print_list():
    proc = subprocess.run(
        [str(BUILD_DIR / "testbench"), "--list"],
        cwd=ROOT_DIR,
        check=True,
        text=True,
        capture_output=True,
    )

    lines = proc.stdout.splitlines()
    in_models = False

    for line in lines:
        print(line)
        if line == "models:":
            in_models = True
            print("  spice")
            continue
        if in_models and not line.startswith("  "):
            in_models = False


def run_one(case_name, model_spec, force=False):
    """Run one model for one case and return (plot_model_name, csv_path).

    Skips regeneration if the output CSV already exists, unless force=True.
    Dispatches to the SPICE runner for model_name == "spice", and to the C++
    testbench binary for all other models.
    """
    model_name, sampling_rate = _split_model_spec(model_spec)
    csv_out = _csv_path(case_name, model_name, sampling_rate)
    csv_out.parent.mkdir(parents=True, exist_ok=True)

    if csv_out.exists() and not force:
        return model_spec, csv_out

    if model_name == "spice":
        cmd = [
            sys.executable,
            "-m",
            "testbench.spice",
            "--case",
            case_name,
            "--output",
            str(csv_out),
        ]
    else:
        cmd = [
            str(BUILD_DIR / "testbench"),
            "--case",
            case_name,
            "--model",
            model_name,
            "--output",
            str(csv_out),
        ]

    if sampling_rate is not None:
        cmd.extend(["--sampling-rate", sampling_rate])

    subprocess.run(cmd, cwd=ROOT_DIR, check=True)
    return model_spec, csv_out


def main():
    args = parse_args()

    if args.list:
        _print_list()
        return 0

    if not args.case:
        raise SystemExit("error: --case is required (or use --list)")
    if not args.model:
        raise SystemExit("error: --model is required")

    inputs = []
    model_names = []
    for model_spec in args.model:
        model_name, csv_out = run_one(args.case, model_spec, force=args.force)
        model_names.append(model_name)
        inputs.append(str(csv_out))

    plot_cmd = [
        sys.executable,
        "-m",
        "testbench.plot",
        "--case",
        args.case,
        "--input",
        *inputs,
        "--model",
        *model_names,
    ]
    subprocess.run(plot_cmd, cwd=ROOT_DIR, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
