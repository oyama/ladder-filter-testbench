# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Plot the output waveform around the moment the input stops.

Compares whether models sustain self-oscillation after strong excitation is
removed.  Each model gets its own subplot, all sharing the same time axis.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from testbench.plot import (
    apply_plot_style,
    default_case_input_paths,
    default_case_output_path,
    get_model_style,
    multi_panel_figsize,
    paper_layout,
)


REPORT_DESCRIPTION = "Self-oscillation RMS amplitude after excitation (final 0.5 s)"

_CASE_NAME = "self_oscillation_sustain"
_FIGURE_NUM = 4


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
        "--window-s",
        type=float,
        default=0.03,
        help="half-width of time window around input stop (s)",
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


def find_divergence_time(df):
    """Return the first time at which output_v is non-finite, or None."""
    mask = ~np.isfinite(df["output_v"])
    if mask.any():
        return float(df.loc[mask, "time_s"].iloc[0])
    return None


def find_input_stop_time(df):
    """Return the last time at which |input_v| > 1% of its peak."""
    peak = df["input_v"].abs().max()
    if peak == 0:
        return float(df["time_s"].max()) / 2.0
    active = df.loc[df["input_v"].abs() > peak * 0.01, "time_s"]
    return float(active.max()) if not active.empty else float(df["time_s"].max()) / 2.0


def compute_metrics(dfs):
    """Return per-model self-oscillation RMS amplitude (mV) in the final 0.5 s.

    All models are included (no SPICE reference comparison); a value well above
    zero indicates that self-oscillation is sustained after the input stops.
    """
    results = {}
    for model_name, df in dfs.items():
        t_end = float(df["time_s"].max())
        mask = df["time_s"] > t_end - 0.5
        tail = df.loc[mask, "output_v"].to_numpy(dtype=np.float64)
        rms_mv = float(np.sqrt(np.mean(tail**2))) * 1000.0
        results[model_name] = {"self-osc RMS (mV)": rms_mv}
    return results


def run(args, root_dir, build_dir):
    apply_plot_style(paper=True)
    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model if args.model is not None else default_model_names()

    if len(input_files) != len(model_names):
        raise ValueError("--input and --models must have the same number of entries")

    output_file = args.output if args.output is not None else default_output_path(build_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    n = len(model_names)
    ncols = 2
    nrows = int(np.ceil(n / ncols))
    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=multi_panel_figsize(nrows, ncols, paper=True, panel_height=0.58),
        sharex=True,
        dpi=400,
    )
    axes = np.atleast_1d(axes).ravel()

    t_stop = None

    dfs = {}
    for input_file, model_name in zip(input_files, model_names):
        dfs[model_name] = pd.read_csv(input_file)

    for ax, model_name in zip(axes, model_names):
        df = dfs[model_name]
        style = get_model_style(model_name)
        ax.set_title(style["label"])
        style["color"] = "black"
        style["linewidth"] = 0.3
        style["linestyle"] = "-"

        if t_stop is None:
            t_stop = find_input_stop_time(df)

        window = args.window_s
        mask = (df["time_s"] >= t_stop - window) & (df["time_s"] <= t_stop + window)
        segment = df.loc[mask]

        ax.plot(
            segment["time_s"],
            segment["output_v"],
            color=style["color"],
            linewidth=style["linewidth"],
            linestyle=style["linestyle"],
        )
        ax.axvline(x=t_stop, color="gray", linewidth=0.5, linestyle="--")
        ax.set_ylim(-0.0092, 0.0092)

        t_div = find_divergence_time(df)
        if t_div is not None:
            ax.text(
                0.5,
                0.5,
                f"diverged at {t_div:.3f} s",
                transform=ax.transAxes,
                ha="center",
                va="center",
                fontsize=10,
                color="black",
                bbox={"facecolor": "none", "edgecolor": "none"},
            )

        ax.set_xlim(t_stop - window, t_stop + window)
        ax.grid(True)

    for ax in axes[n:]:
        ax.remove()

    for ax in axes[:n]:
        ax.tick_params(labelbottom=True, labelleft=True)

    for idx, ax in enumerate(axes[:n]):
        if idx % ncols == 0:
            ax.set_ylabel("Output (V)")
    for ax in axes[max(0, n - ncols) : n]:
        ax.set_xlabel("Time (s)")

    paper_layout(fig, h_pad=0.2, w_pad=0.3)
    fig.savefig(output_file, dpi=400)
    print(f"wrote: {output_file}")

    from testbench.plot import print_metrics

    print_metrics(
        "self_oscillation_sustain",
        "self-oscillation RMS amplitude (final 0.5 s)",
        compute_metrics(dfs),
    )

    if args.show:
        plt.show()
    else:
        plt.close(fig)
