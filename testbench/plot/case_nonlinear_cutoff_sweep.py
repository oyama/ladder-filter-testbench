# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FuncFormatter
import numpy as np
import pandas as pd

from . import (
    HARMONIC_COLORS,
    apply_plot_style,
    default_case_input_paths,
    default_case_output_path,
    get_model_style,
    harmonics_relative_db,
    harmonic_linestyle,
    measure_harmonics,
    multi_panel_figsize,
    paper_layout,
    prepend_metric_summary,
    print_metrics,
    summarize_harmonic_metrics_percent,
)

REPORT_DESCRIPTION = (
    "H2-H9 per-harmonic RMSE vs SPICE over swept cut-off frequency (linear level, H1-normalized)"
)


_CASE_NAME = "nonlinear_cutoff_sweep"
_FIGURE_NUM = 7

_N_HARMONICS = 9
_BASE_FS = 48000.0
_BASE_FRAME_SIZE = 16384
_BASE_HOP_SIZE = 512
_BIN_WIDTH = 3
_XTICKS = [100, 200, 500, 1000, 2000, 4000]


def add_arguments(parser):
    parser.add_argument("--input", type=Path, nargs="+", default=None)
    parser.add_argument("--models", dest="model", nargs="+", default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--show", action="store_true")


def default_input_paths(build_dir):
    return default_case_input_paths(build_dir, _CASE_NAME)


def default_model_names():
    return [
        "spice",
        "huovilainen2004",
        "zavalishin2012",
        "dangelo2014",
        "mystran2012",
        "faust",
        "teensy",
        "daisy",
    ]


def default_output_path(build_dir):
    return default_case_output_path(build_dir, _CASE_NAME, _FIGURE_NUM)


def _analysis_sizes(fs):
    scale = float(fs) / _BASE_FS
    frame_size = max(2048, int(round(_BASE_FRAME_SIZE * scale)))
    hop_size = max(64, int(round(_BASE_HOP_SIZE * scale)))
    return frame_size, hop_size


def _analyze_model_df(df):
    fs = float(df["sampling_rate"].iloc[0])
    f0 = float(df["freq_hz"].iloc[0])
    signal = df["output_v"].to_numpy(dtype=np.float64)
    cutoff = df["cutoff_hz"].to_numpy(dtype=np.float64)
    frame_size, hop_size = _analysis_sizes(fs)

    xs = []
    ys = []
    for start in range(0, len(signal) - frame_size + 1, hop_size):
        end = start + frame_size
        seg = signal[start:end]
        h_amps = measure_harmonics(seg, fs, f0, n_harmonics=_N_HARMONICS, bin_width=_BIN_WIDTH)
        rel_db = harmonics_relative_db(h_amps)
        xs.append(float(cutoff[start + frame_size // 2]))
        ys.append(rel_db)
    return np.array(xs), np.array(ys)


def compute_metrics(dfs, reference_model="spice"):
    if reference_model not in dfs:
        return {}
    ref_x, ref_y = _analyze_model_df(dfs[reference_model])
    if len(ref_x) == 0:
        return {}

    results = {}
    for model_name, df in dfs.items():
        if model_name == reference_model:
            continue
        model_x, model_y = _analyze_model_df(df)
        if len(model_x) == 0:
            continue
        lo = max(ref_x.min(), model_x.min())
        hi = min(ref_x.max(), model_x.max())
        if lo >= hi:
            continue
        grid = np.geomspace(lo, hi, 256)
        row = {}
        for h_idx, h_num in enumerate(range(2, _N_HARMONICS + 1), start=1):
            s = np.interp(grid, ref_x, ref_y[:, h_idx], left=np.nan, right=np.nan)
            m = np.interp(grid, model_x, model_y[:, h_idx], left=np.nan, right=np.nan)
            valid = np.isfinite(s) & np.isfinite(m)
            if np.any(valid):
                s_linear = 10.0 ** (s[valid] / 20.0)
                m_linear = 10.0 ** (m[valid] / 20.0)
                err = m_linear - s_linear
                row[f"H{h_num} RMSE (lin, H1=1)"] = float(np.sqrt(np.mean(err**2)))
        if row:
            results[model_name] = row
    return results


def run(args, root_dir, build_dir):
    apply_plot_style(paper=True)
    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model if args.model is not None else default_model_names()
    if len(input_files) != len(model_names):
        raise ValueError("--input and --models must have the same number of entries")

    output_path = args.output if args.output is not None else default_output_path(build_dir)

    dfs = {name: pd.read_csv(path) for path, name in zip(input_files, model_names)}

    n_models = len(model_names)
    ncols = 2
    nrows = int(np.ceil(n_models / ncols))
    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=multi_panel_figsize(nrows, ncols, paper=True, panel_height=1.0),
        sharex=True,
        squeeze=False,
    )
    axes = axes.flatten()

    legend_ax = None
    if n_models % ncols != 0:
        legend_ax = axes[n_models]
        legend_ax.set_axis_off()

    for ax, model_name in zip(axes, model_names):
        style = get_model_style(model_name)
        x, y = _analyze_model_df(dfs[model_name])
        ax.set_title(style["label"])
        for h_idx in range(1, _N_HARMONICS):
            h_num = h_idx + 1
            color = HARMONIC_COLORS[h_idx - 1]
            ax.plot(
                x,
                y[:, h_idx],
                color=color,
                linestyle=harmonic_linestyle(h_num),
                linewidth=0.8,
                label=f"H{h_num}",
            )
        ax.set_xscale("log")
        ax.set_xlim(100.0, 4000.0)
        ax.xaxis.set_major_locator(FixedLocator(_XTICKS))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{int(value)}"))
        ax.set_ylim(-45, 5)
        ax.grid(True, which="both", alpha=0.3)

    for ax in axes[n_models + (1 if legend_ax is not None else 0) :]:
        ax.remove()

    for idx, ax in enumerate(axes[:n_models]):
        row = idx // ncols
        col = idx % ncols
        ax.set_xlabel("")
        ax.set_ylabel("")
        ax.tick_params(labelbottom=True, labelleft=True)
        if col == 0:
            ax.set_ylabel("Magnitude (dB)", labelpad=2)
    for col in range(ncols):
        for row in range(nrows - 1, -1, -1):
            idx = row * ncols + col
            if idx < n_models:
                axes[idx].set_xlabel("Cutoff Frequency (Hz)")
                break

    handles = [
        Line2D(
            [0],
            [0],
            color=HARMONIC_COLORS[h_idx - 1],
            linestyle=harmonic_linestyle(h_num),
            linewidth=1.0,
            label=f"H{h_num}",
        )
        for h_idx, h_num in enumerate(range(2, _N_HARMONICS + 1), start=1)
    ]
    if legend_ax is not None:
        legend_ax.legend(
            handles=handles,
            loc="upper center",
            ncol=4,
            frameon=False,
            handlelength=1.5,
            columnspacing=0.6,
            handletextpad=0.4,
        )
    paper_layout(fig, h_pad=0.3, w_pad=0.2)
    fig.subplots_adjust(wspace=0.15, right=0.97)
    if legend_ax is None:
        fig.legend(
            handles=handles,
            loc="upper center",
            ncol=_N_HARMONICS - 1,
            frameon=False,
            handlelength=1.5,
            columnspacing=0.5,
            handletextpad=0.3,
            bbox_to_anchor=(0.5, 1.0),
        )
        fig.subplots_adjust(top=0.88)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=400)
    print(f"wrote: {output_path}")
    if args.show:
        plt.show()
    plt.close(fig)

    metrics = prepend_metric_summary(
        compute_metrics(dfs),
        "Table Sweep (% H1)",
        summarize_harmonic_metrics_percent,
    )
    print_metrics(
        "nonlinear_cutoff_sweep",
        f"H2–H{_N_HARMONICS} per-harmonic RMSE vs SPICE",
        metrics,
    )
