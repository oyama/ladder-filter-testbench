# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Plot measured cut-off frequency versus the natural cut-off frequency parameter.

The cut-off is taken as the upper −3 dB crossing relative to the resonance
peak of the ESS-derived response.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from testbench.plot import (
    DB_3,
    apply_plot_style,
    default_case_input_paths,
    default_case_output_path,
    get_model_style,
)
from testbench.plot.linear_analysis import compute_cutoff_summary_data, linear_ticks_in_range


REPORT_DESCRIPTION = "Measured cut-off frequency deviation vs SPICE (cents)"

_CASE_NAME = "linear_cutoff_accuracy"
_FIGURE_NUM = 2


def add_arguments(parser):
    parser.add_argument(
        "--input",
        type=Path,
        nargs="+",
        default=None,
        help="normalized CSV file(s)",
    )
    parser.add_argument(
        "--models",
        dest="model",
        nargs="+",
        default=None,
        help="model name(s), e.g. spice dangelo2014 zavalishin2012",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="output image path",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="show interactive window",
    )


def default_input_paths(build_dir):
    return default_case_input_paths(build_dir, _CASE_NAME)


def default_model_names():
    return ["spice"]


def default_output_path(build_dir):
    return default_case_output_path(build_dir, _CASE_NAME, _FIGURE_NUM)


def measure_cutoff_frequency(freqs, mag_db):
    """Return the upper half-power crossing frequency (−3 dB from the resonance peak)."""
    peak_idx = int(np.argmax(mag_db))
    peak_db = mag_db[peak_idx]
    target_db = peak_db - DB_3

    for i in range(peak_idx, len(freqs) - 1):
        if mag_db[i] >= target_db and mag_db[i + 1] <= target_db:
            f1, f2 = freqs[i], freqs[i + 1]
            m1, m2 = mag_db[i], mag_db[i + 1]
            if m1 == m2:
                return float(f1)
            t = (target_db - m1) / (m2 - m1)
            return float(f1 + t * (f2 - f1))

    return np.nan


def compute_peak_data(df):
    return compute_cutoff_summary_data(df, measure_cutoff_frequency)


def compute_metrics(dfs, reference_model="spice"):
    """Return per-model RMSE and max error of measured cut-off vs reference (cents)."""
    if reference_model not in dfs:
        return {}
    spice_fcs, spice_measured = compute_peak_data(dfs[reference_model])
    if len(spice_fcs) == 0:
        return {}
    results = {}
    for model_name, df in dfs.items():
        if model_name == reference_model:
            continue
        model_fcs, model_measured = compute_peak_data(df)
        if len(model_fcs) == 0:
            continue
        common = np.intersect1d(np.round(spice_fcs).astype(int), np.round(model_fcs).astype(int))
        if len(common) == 0:
            continue
        s_vals = spice_measured[np.isin(np.round(spice_fcs).astype(int), common)]
        m_vals = model_measured[np.isin(np.round(model_fcs).astype(int), common)]
        diff_cents = 1200.0 * np.log2(m_vals / s_vals)
        results[model_name] = {
            "RMSE (cents)": float(np.sqrt(np.mean(diff_cents**2))),
            "max |err| (cents)": float(np.max(np.abs(diff_cents))),
        }
    return results


def run(args, root_dir, build_dir):
    apply_plot_style(paper=True)
    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model if args.model is not None else default_model_names()

    if len(input_files) != len(model_names):
        raise ValueError("--input and --models must have the same number of entries")

    output_file = args.output if args.output is not None else default_output_path(build_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(3.5, 2.2), dpi=400)
    ax.set_aspect("equal")
    x_values = []
    y_values = []

    dfs = {}
    for input_file, model_name in zip(input_files, model_names):
        dfs[model_name] = pd.read_csv(input_file)

    for model_name in model_names:
        df = dfs[model_name]
        nominal_fcs, peak_freqs = compute_peak_data(df)
        x_values.append(nominal_fcs)
        y_values.append(peak_freqs)

        style = get_model_style(model_name)
        ax.plot(
            nominal_fcs,
            peak_freqs,
            color=style["color"],
            linewidth=style["linewidth"],
            linestyle=style["linestyle"],
            label=style["label"],
        )

    axis_max = 4000.0
    xticks = linear_ticks_in_range(0.0, axis_max)
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(x) for x in xticks])
    yticks = linear_ticks_in_range(0.0, axis_max)
    ax.set_yticks(yticks)
    ax.set_yticklabels([str(x) for x in yticks])

    ax.set_xlim(0.0, axis_max)
    ax.set_ylim(0.0, axis_max)
    ax.set_xlabel("Natural Cut-off Frequency Parameter (Hz)")
    ax.set_ylabel("Measured Cut-off Frequency (Hz)")
    ax.grid(True, which="both")
    ax.legend()

    fig.tight_layout(pad=0.4)
    fig.savefig(output_file, dpi=400)
    print(f"wrote: {output_file}")

    from testbench.plot import print_metrics

    print_metrics(
        "linear_cutoff_accuracy",
        "measured cut-off deviation vs SPICE (cents)",
        compute_metrics(dfs),
    )

    if args.show:
        plt.show()
    else:
        plt.close(fig)
