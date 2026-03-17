"""Generate a quantitative metrics summary report across all test cases.

Scans build/results/{case_name}/*.csv for each registered case, calls
compute_metrics(dfs), and writes a Markdown table to stdout or a file.

Usage:
    python -m testbench.report [--build-dir BUILD] [--output FILE]
    make report   (via CMake target)
"""

import argparse
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from testbench.plot import MODEL_ORDER
from testbench.plot import (
    case_linear_frequency_response,
    case_linear_cutoff_accuracy,
    case_linear_resonance_gain,
    case_self_oscillation_sustain,
    case_nonlinear_cutoff_shift,
    case_nonlinear_cutoff_sweep,
    case_nonlinear_harmonic_spectra,
    case_nonlinear_harmonic_evolution,
)

_CASES = [
    ("linear_frequency_response",   case_linear_frequency_response,
     "Magnitude bias and shape deviation vs SPICE (passband + transition band, −40 dB threshold)"),
    ("linear_cutoff_accuracy",       case_linear_cutoff_accuracy,
     "Measured cut-off frequency deviation vs SPICE (cents)"),
    ("linear_resonance_gain",       case_linear_resonance_gain,
     "Q factor deviation vs SPICE"),
    ("self_oscillation_sustain",    case_self_oscillation_sustain,
     "Self-oscillation RMS amplitude after excitation (final 0.5 s)"),
    ("nonlinear_cutoff_shift",      case_nonlinear_cutoff_shift,
     "Resonance peak frequency deviation vs SPICE (cents)"),
    ("nonlinear_cutoff_sweep",      case_nonlinear_cutoff_sweep,
     "H2–H9 per-harmonic RMSE vs SPICE over swept cut-off frequency (dB)"),
    ("nonlinear_harmonic_spectra",  case_nonlinear_harmonic_spectra,
     "H2–H9 per-harmonic RMSE vs SPICE (dB)"),
    ("nonlinear_harmonic_evolution", case_nonlinear_harmonic_evolution,
     "H2–H9 per-harmonic RMSE vs SPICE at k=0 (dB)"),
]


def _load_dfs(results_dir):
    """Load all *.csv files in results_dir as {stem: DataFrame}."""
    dfs = {}
    if not results_dir.exists():
        return dfs
    for csv in sorted(results_dir.glob("*.csv")):
        try:
            dfs[csv.stem] = pd.read_csv(csv)
        except Exception:
            pass
    return dfs


def _md_table(metrics):
    """Format a metrics dict {model_name: {label: value}} as a Markdown table.

    Returns an empty string when metrics is empty.
    """
    present = [m for m in MODEL_ORDER if m in metrics]
    if not present:
        return ""

    all_labels = list(next(iter(metrics.values())).keys())
    header = "| Model | " + " | ".join(all_labels) + " |"
    sep    = "|-------|" + "|".join(["-------"] * len(all_labels)) + "|"
    rows = [header, sep]
    for model_name in present:
        vals = metrics[model_name]
        cells = " | ".join(f"{vals[lbl]:.3f}" for lbl in all_labels)
        rows.append(f"| {model_name} | {cells} |")
    return "\n".join(rows)


def generate_report(build_dir):
    """Return the full Markdown report as a string."""
    lines = [
        "# Ladder Filter Testbench — Quantitative Metrics Report",
        "",
        f"Generated: {date.today()}",
        "",
    ]

    for case_name, module, description in _CASES:
        results_dir = build_dir / "results" / case_name
        dfs = _load_dfs(results_dir)

        lines += [f"## {case_name}", "", f"_{description}_", ""]

        if not dfs:
            lines += [f"_No data found in `{results_dir}`._", ""]
            continue

        try:
            metrics = module.compute_metrics(dfs)
        except Exception as exc:
            lines += [f"_Error computing metrics: {exc}_", ""]
            print(f"[report] ERROR in {case_name}: {exc}", file=sys.stderr)
            continue

        table = _md_table(metrics)
        if table:
            lines += [table, ""]
        else:
            loaded = ", ".join(sorted(dfs.keys()))
            msg = f"_No metrics available. Loaded: {loaded}_"
            lines += [msg, ""]
            print(f"[report] no metrics for {case_name}: loaded={loaded}",
                  file=sys.stderr)

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Generate quantitative metrics report")
    parser.add_argument(
        "--build-dir", type=Path, default=Path("build"),
        help="CMake build directory (default: build)",
    )
    parser.add_argument(
        "--output", type=Path, default=None,
        help="Write Markdown to this file instead of stdout",
    )
    args = parser.parse_args()

    report = generate_report(args.build_dir)

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
        print(f"wrote: {args.output}", file=sys.stderr)
    else:
        print(report)


if __name__ == "__main__":
    main()
