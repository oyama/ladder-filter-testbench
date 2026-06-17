# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Plot measured Q factor versus the natural cut-off frequency parameter.

Q is estimated as Q = fc / Δf, where Δf is the half-power bandwidth of the
resonance peak in the ESS-derived response.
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


REPORT_DESCRIPTION = "Q factor deviation vs SPICE"

_CASE_NAME = "linear_resonance_gain"
_FIGURE_NUM = 3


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


def measure_q_factor(freqs, mag_db):
    """Estimate Q = fc / Δf from the resonance peak and its half-power bandwidth."""
    peak_idx = int(np.argmax(mag_db))
    peak_freq = freqs[peak_idx]
    peak_db = mag_db[peak_idx]

    target_db = peak_db - DB_3

    f_upper = np.nan
    for i in range(peak_idx, len(freqs) - 1):
        if mag_db[i] >= target_db and mag_db[i + 1] <= target_db:
            t = (target_db - mag_db[i]) / (mag_db[i + 1] - mag_db[i])
            f_upper = freqs[i] + t * (freqs[i + 1] - freqs[i])
            break

    f_lower = np.nan
    for i in range(peak_idx, 0, -1):
        if mag_db[i] >= target_db and mag_db[i - 1] <= target_db:
            t = (target_db - mag_db[i]) / (mag_db[i - 1] - mag_db[i])
            f_lower = freqs[i] + t * (freqs[i - 1] - freqs[i])
            break

    if np.isnan(f_upper) or np.isnan(f_lower) or (f_upper - f_lower) <= 0:
        return np.nan

    return float(peak_freq / (f_upper - f_lower))


def compute_q_data(df):
    nominal_fcs, q_values = compute_cutoff_summary_data(df, measure_q_factor)
    keep = q_values > 1
    return nominal_fcs[keep], q_values[keep]


def compute_metrics(dfs, reference_model="spice"):
    """Return per-model RMSE and max error of Q factor vs reference."""
    if reference_model not in dfs:
        return {}
    spice_fcs, spice_q = compute_q_data(dfs[reference_model])
    if len(spice_fcs) == 0:
        return {}
    results = {}
    for model_name, df in dfs.items():
        if model_name == reference_model:
            continue
        model_fcs, model_q = compute_q_data(df)
        if len(model_fcs) == 0:
            continue
        common = np.intersect1d(np.round(spice_fcs).astype(int), np.round(model_fcs).astype(int))
        if len(common) == 0:
            continue
        s_vals = spice_q[np.isin(np.round(spice_fcs).astype(int), common)]
        m_vals = model_q[np.isin(np.round(model_fcs).astype(int), common)]
        diff = m_vals - s_vals
        results[model_name] = {
            "RMSE": float(np.sqrt(np.mean(diff**2))),
            "max |err|": float(np.max(np.abs(diff))),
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
    x_values = []
    y_values = []

    dfs = {}
    for input_file, model_name in zip(input_files, model_names):
        dfs[model_name] = pd.read_csv(input_file)

    for model_name in model_names:
        df = dfs[model_name]
        nominal_fcs, q_values = compute_q_data(df)
        if len(nominal_fcs) == 0:
            continue
        x_values.append(nominal_fcs)
        y_values.append(q_values)
        style = get_model_style(model_name)
        ax.plot(
            nominal_fcs,
            q_values,
            color=style["color"],
            linewidth=style["linewidth"],
            linestyle=style["linestyle"],
            label=style["label"],
        )

    x_min = 0.0
    x_max = 4000.0

    xticks = linear_ticks_in_range(x_min, x_max)
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(x) for x in xticks])

    ax.set_xlim(x_min, x_max)
    ax.set_ylim(0, 5)
    ax.set_xlabel("Natural Cut-off Frequency Parameter (Hz)")
    ax.set_ylabel("Measured Q Factor")
    ax.grid(True)
    ax.legend(loc="upper left")

    fig.tight_layout(pad=0.4)
    fig.savefig(output_file, dpi=400)
    print(f"wrote: {output_file}")

    from testbench.plot import print_metrics

    print_metrics("linear_resonance_gain", "Q factor RMSE vs SPICE", compute_metrics(dfs))

    if args.show:
        plt.show()
    else:
        plt.close(fig)
