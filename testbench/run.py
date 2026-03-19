"""Unified CLI: run one case for selected models and plot the result."""

import argparse
import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT_DIR / "build"

CASE_OPTIONS = {
    "linear_frequency_response": (
        ("--sampling-rate", {"type": float, "metavar": "HZ"}),
        ("--resonance-k", {"type": float}),
        ("--input-amp", {"type": float}),
    ),
    "linear_cutoff_accuracy": (
        ("--sampling-rate", {"type": float, "metavar": "HZ"}),
        ("--resonance-k", {"type": float}),
        ("--input-amp", {"type": float}),
    ),
    "linear_resonance_gain": (
        ("--sampling-rate", {"type": float, "metavar": "HZ"}),
        ("--resonance-k", {"type": float}),
        ("--input-amp", {"type": float}),
    ),
    "self_oscillation_sustain": (
        ("--sampling-rate", {"type": float, "metavar": "HZ"}),
        ("--cutoff-hz", {"type": float}),
        ("--resonance-k", {"type": float}),
        ("--input-amp", {"type": float}),
        ("--input-freq", {"type": float}),
    ),
    "nonlinear_cutoff_shift": (
        ("--sampling-rate", {"type": float, "metavar": "HZ"}),
        ("--cutoff-hz", {"type": float}),
        ("--resonance-k", {"type": float}),
        ("--record-cycles", {"type": int}),
    ),
    "nonlinear_harmonic_spectra": (
        ("--sampling-rate", {"type": float, "metavar": "HZ"}),
        ("--cutoff-hz", {"type": float}),
        ("--resonance-k", {"type": float}),
        ("--input-amp", {"type": float}),
    ),
    "nonlinear_harmonic_evolution": (
        ("--sampling-rate", {"type": float, "metavar": "HZ"}),
        ("--cutoff-hz", {"type": float}),
        ("--input-freq", {"type": float}),
        ("--resonance-k", {"type": float}),
        ("--n-amps", {"type": int}),
        ("--record-cycles", {"type": int}),
        ("--input-csv", {}),
        ("--input-amp", {"type": float}),
    ),
    "nonlinear_cutoff_sweep": (
        ("--sampling-rate", {"type": float, "metavar": "HZ"}),
        ("--resonance-k", {"type": float}),
        ("--input-amp", {"type": float}),
        ("--input-freq", {"type": float}),
    ),
}


def _build_parser(case_name=None):
    parser = argparse.ArgumentParser(
        description="Run a test case for selected models and generate a comparison plot."
    )
    parser.add_argument("case_name", nargs="?", help="case name")
    parser.add_argument(
        "--models",
        dest="models",
        nargs="+",
        metavar="MODEL",
        help="model names; optional @sampling-rate suffix overrides the rate for that model",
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
    parser.add_argument(
        "--describe-case",
        metavar="CASE",
        help="show CLI options for a case",
    )
    parser.add_argument(
        "--figure-label",
        default=None,
        help='override the plot caption prefix, e.g. "Fig. 7."',
    )
    parser.add_argument(
        "--no-caption",
        action="store_true",
        help="suppress the in-image caption entirely",
    )
    parser.add_argument(
        "--plot-output",
        type=Path,
        default=None,
        help="override the output image path",
    )

    if case_name in CASE_OPTIONS:
        for flag, kwargs in CASE_OPTIONS[case_name]:
            parser.add_argument(flag, **kwargs)

    return parser


def parse_args(argv=None):
    base_args, _ = _build_parser().parse_known_args(argv)
    case_name = base_args.case_name or base_args.describe_case
    return _build_parser(case_name).parse_args(argv)


def _split_model_spec(model_spec):
    """Split ``name`` or ``name@rate`` into (name, rate_str | None)."""
    if "@" not in model_spec:
        return model_spec, None
    name, rate = model_spec.split("@", 1)
    return name, rate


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


def _append_case_args(cmd, args, *, backend):
    mappings = [
        ("sampling_rate", "--sampling-rate", "--sampling-rate"),
        ("resonance_k", "--resonance-k", "--resonance-k"),
        ("input_amp", "--input-amp", "--input-amp"),
        ("cutoff_hz", "--cutoff", "--cutoff-hz"),
        ("input_freq", "--freq", "--input-freq"),
        ("record_cycles", "--record-cycles", "--record-cycles"),
        ("n_amps", "--n-amps", "--n-amps"),
        ("input_csv", "--input-csv", "--input-csv"),
    ]

    for attr, cpp_flag, spice_flag in mappings:
        value = getattr(args, attr, None)
        if value is None:
            continue
        flag = cpp_flag if backend == "cpp" else spice_flag
        cmd.extend([flag, str(value)])


def run_one(case_name, model_spec, args):
    """Generate the CSV for one model/case.  Returns (model_spec, csv_path).

    Skips regeneration when the CSV already exists and force is False.
    The per-model @rate suffix takes priority over a CLI --sampling-rate.
    The CSV filename embeds the rate only when the @rate suffix is used.
    """
    model_name, model_rate = _split_model_spec(model_spec)
    effective_rate = model_rate or getattr(args, "sampling_rate", None)
    csv_out = _csv_path(case_name, model_name, model_rate)
    csv_out.parent.mkdir(parents=True, exist_ok=True)

    if csv_out.exists() and not args.force:
        return model_spec, csv_out

    if model_name == "spice":
        cmd = [sys.executable, "-m", "testbench.spice",
               "--case", case_name, "--output", str(csv_out)]
        _append_case_args(cmd, args, backend="spice")
    else:
        cmd = [str(BUILD_DIR / "testbench"),
               "--case", case_name, "--models", model_name,
               "--output", str(csv_out)]
        _append_case_args(cmd, args, backend="cpp")

    if effective_rate is not None:
        cmd.extend(["--sampling-rate", str(effective_rate)])

    subprocess.run(cmd, cwd=ROOT_DIR, check=True)
    return model_spec, csv_out


def main():
    args = parse_args()

    if args.list:
        _print_list()
        return 0

    if args.describe_case:
        parser = _build_parser(args.describe_case)
        parser.print_help()
        return 0

    if not args.case_name:
        raise SystemExit("error: case_name is required (or use --list)")
    if not args.models:
        raise SystemExit("error: --models is required")

    inputs = []
    plot_model_names = []
    for model_spec in args.models:
        model_spec, csv_out = run_one(args.case_name, model_spec, args)
        plot_model_names.append(model_spec)
        inputs.append(str(csv_out))

    subprocess.run(
        [sys.executable, "-m", "testbench.plot",
         "--case", args.case_name,
         "--input", *inputs,
         "--models", *plot_model_names,
         *([] if args.figure_label is None else ["--figure-label", args.figure_label]),
         *(["--no-caption"] if args.no_caption else []),
         *([] if args.plot_output is None else ["--output", str(args.plot_output)])],
        cwd=ROOT_DIR,
        check=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
