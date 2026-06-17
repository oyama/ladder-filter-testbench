# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""
Harmonic structure vs input level — model comparison plot.

For a specified resonance k, plots H2-H9 levels (relative to H1) versus
input amplitude for each model, stacked vertically.

Usage:
    testbench-run nonlinear_drive_sweep --models spice huovilainen2004 --resonance-k 0.0
    testbench-run nonlinear_drive_sweep --models spice huovilainen2004 --resonance-k 2.0
"""

from math import ceil
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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
)


REPORT_DESCRIPTION = "H2-H9 per-harmonic RMSE vs SPICE at k=0 (linear level, H1-normalized)"

_CASE_NAME = "nonlinear_drive_sweep"
_FIGURE_NUM = 8

_N_HARMONICS = 9
_BIN_WIDTH = 3  # ± bins around each harmonic peak


def add_arguments(parser):
    parser.add_argument(
        "--input",
        type=Path,
        nargs="+",
        default=None,
        help="CSV file(s) with columns: cutoff_hz,resonance_k,freq_hz,input_amp,"
        "sampling_rate,num_samples,time_s,output_v",
    )
    parser.add_argument(
        "--models",
        dest="model",
        nargs="+",
        default=None,
        help="model name(s) matching --input order",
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
    parser.add_argument(
        "--k",
        type=float,
        default=0.0,
        help="resonance k value to plot (default: 0.0)",
    )


def default_input_paths(build_dir):
    return default_case_input_paths(build_dir, _CASE_NAME)


def default_model_names():
    return ["spice"]


def default_output_path(build_dir):
    return default_case_output_path(build_dir, _CASE_NAME, _FIGURE_NUM)


def _analyze_model_df(df, resonance_k, n_harmonics=_N_HARMONICS):
    """Compute harmonic levels normalised to H1 for compute_metrics.

    Returns (amp_arr, rel_db_mat) where rel_db_mat[i, h] =
    20*log10(H_{h+1} / H1[i]). This matches the plot normalization and keeps
    the report metric focused on differences in harmonic balance.
    """
    mask = np.isclose(df["resonance_k"].values, resonance_k, atol=1e-6)
    df_k = df[mask]
    if df_k.empty:
        return None, None

    fs = float(df_k["sampling_rate"].iloc[0])
    fundamental = float(df_k["freq_hz"].iloc[0])

    amps = sorted(df_k["input_amp"].unique())
    amp_arr = []
    rel_db_mat = []

    for amp in amps:
        seg = df_k[np.isclose(df_k["input_amp"].values, amp, atol=1e-9)]
        signal = seg["output_v"].to_numpy(dtype=np.float64)
        h_amps = measure_harmonics(
            signal, fs, fundamental, n_harmonics=n_harmonics, bin_width=_BIN_WIDTH
        )
        row = harmonics_relative_db(h_amps)
        amp_arr.append(amp)
        rel_db_mat.append(row)

    return np.array(amp_arr), np.array(rel_db_mat)


def compute_metrics(dfs, resonance_k=0.0, reference_model="spice"):
    """Return per-harmonic RMSE of H2–H9 harmonic balance vs reference in linear H1-normalized units.

    Harmonic levels are compared at common input amplitudes, but the summary
    metric converts the plotted H1-normalized dB levels back to linear
    amplitude. This reduces the influence of large dB deviations in very weak
    harmonics.

    Returns {} when the reference is absent or has no valid measurements at resonance_k.
    """
    if reference_model not in dfs:
        return {}
    ref_amps, ref_db_mat = _analyze_model_df(dfs[reference_model], resonance_k)
    if ref_amps is None or len(ref_amps) == 0:
        return {}

    results = {}
    for model_name, df in dfs.items():
        if model_name == reference_model:
            continue
        model_amps, model_db_mat = _analyze_model_df(df, resonance_k)
        if model_amps is None or len(model_amps) == 0:
            continue

        # Compare only at amplitude values present in both datasets.
        s_r = np.round(ref_amps, 8)
        m_r = np.round(model_amps, 8)
        common = np.intersect1d(s_r, m_r)
        if len(common) == 0:
            continue
        s_mask = np.isin(s_r, common)
        m_mask = np.isin(m_r, common)

        # Error matrix: shape (n_common, 8) for H2..H9
        s_vals = ref_db_mat[s_mask, 1:9]
        m_vals = model_db_mat[m_mask, 1:9]
        valid = np.isfinite(s_vals) & np.isfinite(m_vals)
        s_linear = np.where(valid, 10.0 ** (s_vals / 20.0), np.nan)
        m_linear = np.where(valid, 10.0 ** (m_vals / 20.0), np.nan)
        err = m_linear - s_linear

        row = {}
        for h_idx, h_num in enumerate(range(2, _N_HARMONICS + 1)):
            col = err[:, h_idx]
            finite = col[np.isfinite(col)]
            if len(finite):
                row[f"H{h_num} RMSE (lin, H1=1)"] = float(np.sqrt(np.mean(finite**2)))
        if row:
            results[model_name] = row
    return results


def _analyze_model_csv(csv_path, resonance_k, n_harmonics=_N_HARMONICS):
    """Read a model CSV, validate resonance_k is present, then delegate to _analyze_model_df."""
    df = pd.read_csv(csv_path)
    mask = np.isclose(df["resonance_k"].values, resonance_k, atol=1e-6)
    if not mask.any():
        available = sorted(df["resonance_k"].unique())
        raise ValueError(
            f"resonance_k={resonance_k} not found in {csv_path}. Available: {available}"
        )
    return _analyze_model_df(df, resonance_k, n_harmonics)


# ── Plot ──────────────────────────────────────────────────────────────────────


def plot(input_files, model_names, output_path, args):
    apply_plot_style(paper=True)

    resonance_k = args.k
    n_models = len(input_files)
    n_cols = 1 if n_models == 1 else 2
    n_rows = ceil(n_models / n_cols)
    fig, axes_2d = plt.subplots(
        n_rows,
        n_cols,
        figsize=multi_panel_figsize(n_rows, n_cols, paper=True, panel_height=1.0),
        sharex=True,
        squeeze=False,
    )
    axes_flat = axes_2d.flatten()

    legend_ax = None
    if n_models % n_cols != 0:
        legend_ax = axes_flat[n_models]
        legend_ax.set_axis_off()
        for idx in range(n_models + 1, n_rows * n_cols):
            fig.delaxes(axes_flat[idx])
    else:
        for idx in range(n_models, n_rows * n_cols):
            fig.delaxes(axes_flat[idx])

    for ax, csv_path, model_name in zip(axes_flat, input_files, model_names):
        style = get_model_style(model_name)
        ax.set_title(style["label"])

        try:
            amp_arr, rel_db_mat = _analyze_model_csv(csv_path, resonance_k, _N_HARMONICS)
        except Exception as exc:
            ax.text(
                0.5,
                0.5,
                str(exc),
                transform=ax.transAxes,
                ha="center",
                va="center",
                fontsize=6,
                color="red",
            )
            ax.set_ylabel("Magnitude (dB)", labelpad=2)
            continue

        for h_idx in range(1, _N_HARMONICS):  # H2..H9
            h_num = h_idx + 1
            color = HARMONIC_COLORS[h_idx - 1]
            label = f"H{h_num}"
            ax.plot(
                amp_arr,
                rel_db_mat[:, h_idx],
                color=color,
                linestyle=harmonic_linestyle(h_num),
                label=label,
                alpha=1.0,
            )

        ax.set_ylim(-45, 5)
        ax.grid(True, which="both", alpha=0.3)
    for idx in range(n_models):
        ax = axes_flat[idx]
        row = idx // n_cols
        col = idx % n_cols
        ax.set_xlabel("")
        ax.set_ylabel("")
        ax.tick_params(labelbottom=True, labelleft=True)
        if col == 0:
            ax.set_ylabel("Magnitude (dB)", labelpad=2)
    for col in range(n_cols):
        for row in range(n_rows - 1, -1, -1):
            idx = row * n_cols + col
            if idx < n_models:
                axes_2d[row][col].set_xlabel("Input Amplitude (V)")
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

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=400)
        print(f"wrote: {output_path}")
    if args.show:
        plt.show()
    plt.close(fig)


def run(args, root_dir, build_dir):
    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model if args.model is not None else default_model_names()

    if len(input_files) != len(model_names):
        raise ValueError("--input and --models must have the same number of entries")

    output_path = args.output if args.output is not None else default_output_path(build_dir)

    dfs = {}
    for input_file, model_name in zip(input_files, model_names):
        dfs[model_name] = pd.read_csv(input_file)

    plot(input_files, model_names, output_path, args)

    from testbench.plot import (
        prepend_metric_summary,
        print_metrics,
        summarize_harmonic_metrics_percent,
    )

    metrics = prepend_metric_summary(
        compute_metrics(dfs, resonance_k=args.k),
        "Table Level (% H1)",
        summarize_harmonic_metrics_percent,
    )
    print_metrics(
        "nonlinear_drive_sweep",
        f"H2–H{_N_HARMONICS} per-harmonic RMSE vs SPICE at k={args.k:.4g}",
        metrics,
    )
