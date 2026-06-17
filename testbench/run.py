# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Unified CLI: run one case for selected models and plot the result."""

import argparse
import subprocess
import sys
from pathlib import Path

from testbench.case_metadata import CASE_NAMES
from testbench.case_metadata import CASE_OPTIONS
from testbench.paths import BUILD_DIR, ROOT_DIR

ALL_CASES = CASE_NAMES


def _build_parser(case_name=None):
    parser = argparse.ArgumentParser(
        description="Run a test case for selected models and generate a comparison plot."
    )
    parser.add_argument("case_name", nargs="?", help="case name, or 'all' for every case")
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
        if line == "cases:":
            print("  all")
            continue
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
        ("duration", "--duration", "--duration"),
        ("cutoff", "--cutoff", "--cutoff"),
        ("cutoff_start", "--cutoff-start", "--cutoff-start"),
        ("cutoff_end", "--cutoff-end", "--cutoff-end"),
        ("steps_per_octave", "--steps-per-octave", "--steps-per-octave"),
        ("f_start", "--f-start", "--f-start"),
        ("f_end", "--f-end", "--f-end"),
        ("input_freq", "--input-freq", "--input-freq"),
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
        cmd = [sys.executable, "-m", "testbench.spice", case_name, "--output", str(csv_out)]
        _append_case_args(cmd, args, backend="spice")
    else:
        cmd = [
            str(BUILD_DIR / "testbench"),
            case_name,
            "--models",
            model_name,
            "--output",
            str(csv_out),
        ]
        _append_case_args(cmd, args, backend="cpp")

    if effective_rate is not None:
        cmd.extend(["--sampling-rate", str(effective_rate)])

    subprocess.run(cmd, cwd=ROOT_DIR, check=True)
    return model_spec, csv_out


def _run_case(case_name, args):
    inputs = []
    plot_model_names = []
    for model_spec in args.models:
        model_spec, csv_out = run_one(case_name, model_spec, args)
        plot_model_names.append(model_spec)
        inputs.append(str(csv_out))
    subprocess.run(
        [
            sys.executable,
            "-m",
            "testbench.plot",
            case_name,
            "--input",
            *inputs,
            "--models",
            *plot_model_names,
            *([] if args.plot_output is None else ["--output", str(args.plot_output)]),
        ],
        cwd=ROOT_DIR,
        check=True,
    )


def _print_all_summary(results):
    succeeded = [case_name for case_name, ok, _ in results if ok]
    failed = [(case_name, err) for case_name, ok, err in results if not ok]

    print("\nAll-case summary")
    print(f"  Succeeded: {len(succeeded)}/{len(results)}")
    if failed:
        print(f"  Failed: {len(failed)}/{len(results)}")
        for case_name, err in failed:
            print(f"  - {case_name}: {err}")
    else:
        print("  Failed: 0")

    print(f"  Output root: {BUILD_DIR / 'results'}")


def main():
    try:
        args = parse_args()

        if args.list:
            _print_list()
            return 0

        if args.describe_case:
            if args.describe_case != "all" and args.describe_case not in CASE_OPTIONS:
                raise SystemExit(
                    f"Case Not Found: {args.describe_case!r} (use --list to see available cases)"
                )
            parser = _build_parser(args.describe_case)
            parser.print_help()
            return 0

        if not args.case_name:
            _build_parser().print_usage(sys.stderr)
            raise SystemExit("error: case_name is required (or use --list)")
        if args.case_name != "all" and args.case_name not in CASE_OPTIONS:
            raise SystemExit(f"Case Not Found: {args.case_name!r}")
        if not args.models:
            raise SystemExit("error: --models is required")
        if args.case_name == "all" and args.plot_output is not None:
            raise SystemExit("error: --plot-output cannot be used with 'all'")

        if args.case_name == "all":
            results = []
            for case_name in ALL_CASES:
                try:
                    _run_case(case_name, args)
                except subprocess.CalledProcessError as exc:
                    results.append((case_name, False, str(exc)))
                else:
                    results.append((case_name, True, ""))
            _print_all_summary(results)
            return 0 if all(ok for _, ok, _ in results) else 1

        _run_case(args.case_name, args)
        return 0
    except KeyboardInterrupt:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
