from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FixedLocator, FuncFormatter
from scipy.signal import get_window

from . import (
    add_figure_label_argument,
    apply_plot_style,
    compose_caption,
    draw_caption,
    draw_multi_panel_caption,
    format_model_labels,
    harmonic_linestyle,
    get_model_style,
    multi_panel_figsize,
    print_metrics,
)

apply_plot_style()
mpl.rcParams.update({
    "font.size": 6,
    "axes.titlesize": 10,
    "axes.labelsize": 10,
    "legend.fontsize": 7,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
})

_N_HARMONICS = 9
_FRAME_SIZE = 16384
_HOP_SIZE = 512
_BIN_WIDTH = 3
_CMAP = plt.cm.tab10
_HARMONIC_COLORS = [_CMAP(i // 2) for i in range(10)]
_XTICKS = [100, 200, 500, 1000, 2000, 4000]


def add_arguments(parser):
    add_figure_label_argument(parser)
    parser.add_argument("--input", type=Path, nargs="+", default=None)
    parser.add_argument("--models", dest="model", nargs="+", default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--show", action="store_true")


def default_input_paths(build_dir):
    return [build_dir / "results" / "nonlinear_cutoff_sweep" / "spice.csv"]


def default_model_names():
    return [
        "spice",
        "huovilainen2004",
        "zavalishin2012",
        "dangelo2014",
        "mystran2012",
        "csound",
        "faust",
        "teensy",
        "daisy",
        "juce",
    ]


def default_output_path(build_dir):
    return build_dir / "results" / "nonlinear_cutoff_sweep" / "Figure_7.png"


def _measure_harmonics(signal, fs, fundamental):
    N = len(signal)
    window = get_window("hann", N)
    spectrum = np.fft.rfft(signal * window)
    mag = np.abs(spectrum) * 2.0 / window.sum()
    df = fs / N
    amplitudes = []
    for h in range(1, _N_HARMONICS + 1):
        f_h = fundamental * h
        if f_h >= fs / 2.0:
            amplitudes.append(np.nan)
            continue
        center = int(round(f_h / df))
        lo = max(1, center - _BIN_WIDTH)
        hi = min(len(mag) - 1, center + _BIN_WIDTH)
        amplitudes.append(float(np.max(mag[lo:hi + 1])))
    return amplitudes


def _analyze_model_df(df):
    fs = float(df["sampling_rate"].iloc[0])
    f0 = float(df["freq_hz"].iloc[0])
    signal = df["output_v"].to_numpy(dtype=np.float64)
    cutoff = df["cutoff_hz"].to_numpy(dtype=np.float64)

    xs = []
    ys = []
    for start in range(0, len(signal) - _FRAME_SIZE + 1, _HOP_SIZE):
        end = start + _FRAME_SIZE
        seg = signal[start:end]
        h_amps = _measure_harmonics(seg, fs, f0)
        h1 = h_amps[0] if h_amps[0] and np.isfinite(h_amps[0]) and h_amps[0] > 0 else np.nan
        rel_db = []
        for amp in h_amps:
            if np.isnan(amp) or np.isnan(h1) or amp <= 0:
                rel_db.append(np.nan)
            else:
                rel_db.append(20.0 * np.log10(amp / h1))
        xs.append(float(cutoff[start + _FRAME_SIZE // 2]))
        ys.append(rel_db)
    return np.array(xs), np.array(ys)


def compute_metrics(dfs):
    if "spice" not in dfs:
        return {}
    spice_x, spice_y = _analyze_model_df(dfs["spice"])
    if len(spice_x) == 0:
        return {}

    results = {}
    for model_name, df in dfs.items():
        if model_name == "spice":
            continue
        model_x, model_y = _analyze_model_df(df)
        if len(model_x) == 0:
            continue
        lo = max(spice_x.min(), model_x.min())
        hi = min(spice_x.max(), model_x.max())
        if lo >= hi:
            continue
        grid = np.geomspace(lo, hi, 256)
        row = {}
        for h_idx, h_num in enumerate(range(2, _N_HARMONICS + 1), start=1):
            s = np.interp(grid, spice_x, spice_y[:, h_idx], left=np.nan, right=np.nan)
            m = np.interp(grid, model_x, model_y[:, h_idx], left=np.nan, right=np.nan)
            valid = np.isfinite(s) & np.isfinite(m)
            if np.any(valid):
                err = m[valid] - s[valid]
                row[f"H{h_num} RMSE (dB)"] = float(np.sqrt(np.mean(err ** 2)))
        if row:
            results[model_name] = row
    return results


def run(args, root_dir, build_dir):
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
        figsize=multi_panel_figsize(nrows, ncols),
        sharex=True,
        squeeze=False,
    )
    axes = axes.flatten()

    for ax, model_name in zip(axes, model_names):
        style = get_model_style(model_name)
        x, y = _analyze_model_df(dfs[model_name])
        ax.set_title(style["label"])
        for h_idx in range(1, _N_HARMONICS):
            h_num = h_idx + 1
            color = _HARMONIC_COLORS[h_idx - 1]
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
        ax.set_ylabel("Magnitude (dB)")
        ax.grid(True, which="both", alpha=0.3)
        if model_name == "spice":
            ax.legend(loc="upper right", ncol=4, frameon=False, fontsize=8)
        if model_name == "juce":
            ax.text(
                0.02,
                0.04,
                "Wrapper limitation:\nparameter smoothing workaround\nbreaks swept-cutoff measurement.",
                transform=ax.transAxes,
                ha="left",
                va="bottom",
                fontsize=5,
                color="black",
                bbox={"facecolor": "white", "edgecolor": "black", "boxstyle": "round,pad=0.2"},
            )

    for ax in axes[n_models:]:
        ax.remove()

    for index, ax in enumerate(axes[:n_models]):
        if index // ncols == nrows - 1:
            ax.set_xlabel("Cutoff Frequency (Hz)")

    first_df = next(iter(dfs.values()))
    f0 = float(first_df["freq_hz"].iloc[0])
    k = float(first_df["resonance_k"].iloc[0])
    draw_multi_panel_caption(
        fig,
        "" if args.no_caption else compose_caption(
            args.figure_label,
            "Fig. 7.",
            "Nonlinear harmonic structure versus swept cut-off frequency "
            "relative to the reference ladder filter circuit simulated in "
            f"SPICE, comparing {format_model_labels(model_names)}. Measured "
            f"for a {f0:.3f}-Hz sawtooth input to show how harmonic levels "
            f"relative to H1 change as the cut-off is swept from 20 Hz to "
            f"15 kHz at resonance k = {k:.4g}."
        ),
        width=120,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200)
    print(f"wrote: {output_path}")
    if args.show:
        plt.show()
    plt.close(fig)

    print_metrics(
        "nonlinear_cutoff_sweep",
        f"H2–H{_N_HARMONICS} per-harmonic RMSE vs SPICE",
        compute_metrics(dfs),
    )
