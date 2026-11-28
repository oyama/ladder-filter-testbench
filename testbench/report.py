# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Generate a quantitative metrics summary report across all test cases.

Scans build/results/{case_name}/*.csv for each registered case, calls
compute_metrics(dfs), and writes a Markdown table to stdout or a file.

Usage:
    testbench-report [--build-dir BUILD] [--output FILE]
"""

import argparse
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from testbench.plot import (
    MODEL_ORDER,
    get_model_style,
    sort_model_names,
    summarize_harmonic_metrics_percent,
    summarize_linear_metrics_db,
    case_linear_frequency_response,
    case_linear_cutoff_accuracy,
    case_linear_resonance_gain,
    case_self_oscillation_sustain,
    case_nonlinear_cutoff_shift,
    case_nonlinear_cutoff_sweep,
    case_nonlinear_harmonic_spectra,
    case_nonlinear_drive_sweep,
)

_CASES = [
    ("linear_frequency_response", case_linear_frequency_response),
    ("linear_cutoff_accuracy", case_linear_cutoff_accuracy),
    ("linear_resonance_gain", case_linear_resonance_gain),
    ("self_oscillation_sustain", case_self_oscillation_sustain),
    ("nonlinear_cutoff_shift", case_nonlinear_cutoff_shift),
    ("nonlinear_cutoff_sweep", case_nonlinear_cutoff_sweep),
    ("nonlinear_harmonic_spectra", case_nonlinear_harmonic_spectra),
    ("nonlinear_drive_sweep", case_nonlinear_drive_sweep),
]

_KNOWN_MODELS = set(MODEL_ORDER)

_CASE_REQUIRED_COLUMNS = {
    "linear_frequency_response": {"cutoff_hz", "sampling_rate", "time_s", "input_v", "output_v"},
    "linear_cutoff_accuracy": {"cutoff_hz", "sampling_rate", "time_s", "input_v", "output_v"},
    "linear_resonance_gain": {"cutoff_hz", "sampling_rate", "time_s", "input_v", "output_v"},
    "self_oscillation_sustain": {"sampling_rate", "time_s", "output_v"},
    "nonlinear_cutoff_shift": {"freq_hz", "input_amp", "sampling_rate", "time_s", "output_v"},
    "nonlinear_cutoff_sweep": {
        "cutoff_hz",
        "freq_hz",
        "sampling_rate",
        "time_s",
        "output_v",
    },
    "nonlinear_harmonic_spectra": {"sampling_rate", "time_s", "output_v"},
    "nonlinear_drive_sweep": {"freq_hz", "input_amp", "resonance_k", "output_v"},
}


def _is_known_model_csv(csv_path: Path) -> bool:
    stem = csv_path.stem
    model_name = stem.split("@", 1)[0]
    return model_name in _KNOWN_MODELS


def _read_header_columns(csv_path: Path) -> set[str]:
    return set(pd.read_csv(csv_path, nrows=0).columns)


def _load_dfs(results_dir, *, required_columns=None, ignore_bad_csv=False):
    """Load all *.csv files in results_dir as {stem: DataFrame}."""
    dfs = {}
    if not results_dir.exists():
        return dfs
    for csv in sorted(results_dir.glob("*.csv")):
        if not _is_known_model_csv(csv):
            continue
        try:
            if required_columns is not None:
                columns = _read_header_columns(csv)
                if not required_columns.issubset(columns):
                    if ignore_bad_csv:
                        print(
                            f"[report] WARN: skipping CSV with unexpected columns: {csv}",
                            file=sys.stderr,
                        )
                        continue
                    missing = ", ".join(sorted(required_columns - columns))
                    raise RuntimeError(f"unexpected columns in {csv}; missing: {missing}")
            dfs[csv.stem] = pd.read_csv(csv)
        except (pd.errors.ParserError, OSError) as exc:
            if ignore_bad_csv:
                print(f"[report] WARN: failed to read CSV: {csv} ({exc})", file=sys.stderr)
                continue
            raise RuntimeError(f"failed to read CSV: {csv}") from exc
    return dfs


def _format_value(label, value):
    if label == "Linear (dB)":
        return f"{value:.3f}"
    if label.endswith("(% H1)"):
        return f"{value:.2f}"
    return f"{value:.3f}"


def _md_table_rows(rows, labels, order):
    present = [name for name in order if name in rows]
    if not present:
        return ""
    header = "| Model | " + " | ".join(labels) + " |"
    sep = "|-------|" + "|".join(["-------"] * len(labels)) + "|"
    out = [header, sep]
    for name in present:
        vals = rows[name]
        cells = " | ".join(
            _format_value(label, vals[label]) if label in vals else "n/a" for label in labels
        )
        out.append(f"| {name} | {cells} |")
    return "\n".join(out)


def _build_comparison_summary(build_dir, models, labels_by_model, *, ignore_bad_csv=False):
    linear_metrics = case_linear_frequency_response.compute_metrics(
        _load_dfs(
            build_dir / "results" / "linear_frequency_response",
            required_columns=_CASE_REQUIRED_COLUMNS["linear_frequency_response"],
            ignore_bad_csv=ignore_bad_csv,
        )
    )
    spectra_metrics = case_nonlinear_harmonic_spectra.compute_metrics(
        _load_dfs(
            build_dir / "results" / "nonlinear_harmonic_spectra",
            required_columns=_CASE_REQUIRED_COLUMNS["nonlinear_harmonic_spectra"],
            ignore_bad_csv=ignore_bad_csv,
        )
    )
    sweep_metrics = case_nonlinear_cutoff_sweep.compute_metrics(
        _load_dfs(
            build_dir / "results" / "nonlinear_cutoff_sweep",
            required_columns=_CASE_REQUIRED_COLUMNS["nonlinear_cutoff_sweep"],
            ignore_bad_csv=ignore_bad_csv,
        )
    )
    level_metrics = case_nonlinear_drive_sweep.compute_metrics(
        _load_dfs(
            build_dir / "results" / "nonlinear_drive_sweep",
            required_columns=_CASE_REQUIRED_COLUMNS["nonlinear_drive_sweep"],
            ignore_bad_csv=ignore_bad_csv,
        )
    )

    rows = {}
    for model_name in models:
        if (
            model_name not in linear_metrics
            or model_name not in spectra_metrics
            or model_name not in sweep_metrics
            or model_name not in level_metrics
        ):
            continue
        rows[labels_by_model[model_name]] = {
            "Linear (dB)": summarize_linear_metrics_db(linear_metrics[model_name]),
            "Spectra (% H1)": summarize_harmonic_metrics_percent(spectra_metrics[model_name]),
            "Sweep (% H1)": summarize_harmonic_metrics_percent(sweep_metrics[model_name]),
            "Level (% H1)": summarize_harmonic_metrics_percent(level_metrics[model_name]),
        }
    return rows


def _summary_sections(build_dir, *, ignore_bad_csv=False):
    mixed_models = ["huovilainen2004", "dangelo2014", "zavalishin2012", "mystran2012"]
    mixed_labels = {name: get_model_style(name)["label"] for name in mixed_models}
    structure_models = [
        "zavalishin2012",
        "zavalishin2012_atan",
        "zavalishin2012_softclip",
        "zavalishin2012_boundary_in_fb",
        "zavalishin2012_boundary_in",
    ]
    structure_labels = {
        "zavalishin2012": "1+4 stage tanh",
        "zavalishin2012_atan": "1+4 stage atan",
        "zavalishin2012_boundary_in_fb": "tanh(in)+tanh(FB)",
        "zavalishin2012_boundary_in": "tanh(in+FB)",
        "zavalishin2012_softclip": "1+4 stage soft clip",
    }

    mixed_rows = _build_comparison_summary(
        build_dir, mixed_models, mixed_labels, ignore_bad_csv=ignore_bad_csv
    )
    structure_rows = _build_comparison_summary(
        build_dir, structure_models, structure_labels, ignore_bad_csv=ignore_bad_csv
    )

    sections = []
    labels = ["Linear (dB)", "Spectra (% H1)", "Sweep (% H1)", "Level (% H1)"]

    sections += ["## Mixed Comparison Summary", ""]
    mixed_table = _md_table_rows(mixed_rows, labels, [mixed_labels[m] for m in mixed_models])
    sections += [mixed_table if mixed_table else "_Summary data unavailable._", ""]

    sections += ["## Structure Ablation Summary", ""]
    structure_table = _md_table_rows(
        structure_rows,
        labels,
        [structure_labels[m] for m in structure_models],
    )
    sections += [structure_table if structure_table else "_Summary data unavailable._", ""]
    return sections


def generate_report(build_dir, *, ignore_bad_csv=False):
    """Return the full Markdown report as a string."""
    lines = [
        "# Ladder Filter Testbench — Quantitative Metrics Report",
        "",
        f"Generated: {date.today()}",
        "",
    ]

    lines += _summary_sections(build_dir, ignore_bad_csv=ignore_bad_csv)

    for case_name, module in _CASES:
        results_dir = build_dir / "results" / case_name
        dfs = _load_dfs(
            results_dir,
            required_columns=_CASE_REQUIRED_COLUMNS.get(case_name),
            ignore_bad_csv=ignore_bad_csv,
        )
        description = getattr(module, "REPORT_DESCRIPTION", "")

        lines += [f"## {case_name}", ""]
        if description:
            lines += [f"_{description}_", ""]

        if not dfs:
            lines += [f"_No data found in `{results_dir}`._", ""]
            continue

        # Every compute_metrics looks up the literal key "spice" as its reference.
        if "spice" not in dfs and any(name.partition("@")[0] == "spice" for name in dfs):
            print(
                f"[report] WARN: {case_name}: only rate-suffixed SPICE results found; "
                "metrics need an unsuffixed spice.csv as the reference.",
                file=sys.stderr,
            )

        try:
            metrics = module.compute_metrics(dfs)
        except Exception as exc:
            lines += [f"_Error computing metrics: {exc}_", ""]
            print(f"[report] ERROR in {case_name}: {exc}", file=sys.stderr)
            continue

        # Union of the labels, in first-seen order: models can report different
        # sets (e.g. fewer harmonics below Nyquist at a lower sampling rate).
        labels = list(dict.fromkeys(label for row in metrics.values() for label in row))
        # Order the keys that are actually present, so rate-suffixed results
        # such as "teensy@44100" are listed instead of silently dropped.
        table = _md_table_rows(metrics, labels, sort_model_names(metrics))
        if table:
            lines += [table, ""]
        else:
            loaded = ", ".join(sorted(dfs.keys()))
            msg = f"_No metrics available. Loaded: {loaded}_"
            lines += [msg, ""]
            print(f"[report] no metrics for {case_name}: loaded={loaded}", file=sys.stderr)

    return "\n".join(lines)


def main():
    try:
        parser = argparse.ArgumentParser(description="Generate quantitative metrics report")
        parser.add_argument(
            "--build-dir",
            type=Path,
            default=Path("build"),
            help="CMake build directory (default: build)",
        )
        parser.add_argument(
            "--output",
            type=Path,
            default=None,
            help="Write Markdown to this file instead of stdout",
        )
        parser.add_argument(
            "--ignore-bad-csv",
            action="store_true",
            help="Continue report generation even if some CSV files are unreadable",
        )
        args = parser.parse_args()

        report = generate_report(args.build_dir, ignore_bad_csv=args.ignore_bad_csv)

        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(report, encoding="utf-8")
            print(f"wrote: {args.output}", file=sys.stderr)
        else:
            print(report)
        return 0
    except KeyboardInterrupt:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
