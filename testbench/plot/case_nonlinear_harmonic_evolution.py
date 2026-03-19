"""
Harmonic structure vs input level — model comparison plot.

For a specified resonance k, plots H2-H9 levels (relative to H1) versus
input amplitude for each model, stacked vertically.

Usage:
    python -m testbench.plot --case nonlinear_harmonic_evolution --k 0.0
    python -m testbench.plot --case nonlinear_harmonic_evolution --k 2.0 --input a.csv b.csv
"""

from pathlib import Path
from math import ceil

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.signal import get_window

from . import (
    add_figure_label_argument,
    apply_plot_style,
    compose_caption,
    draw_caption,
    draw_multi_panel_caption,
    format_model_labels,
    get_model_style,
    harmonic_linestyle,
    multi_panel_figsize,
)

apply_plot_style()
mpl.rcParams.update({
    "font.size":        6,
    "axes.titlesize":   10,
    "axes.labelsize":   10,
    "legend.fontsize":  7,
    "xtick.labelsize":  8,
    "ytick.labelsize":  8,
    "axes.linewidth":   0.6,
    "lines.linewidth":  0.8,
    "grid.linewidth":   0.3,
})

# ── Harmonic colours: adjacent pair shares a colour; odd=solid, even=dashed ──
_CMAP = plt.cm.tab10
_HARMONIC_COLORS = [_CMAP(i // 2) for i in range(10)]   # H2..H10 → indices 0..8

_N_HARMONICS = 9
_BIN_WIDTH   = 3     # ± bins around each harmonic peak


def add_arguments(parser):
    add_figure_label_argument(parser)
    parser.add_argument(
        "--input", type=Path, nargs="+", default=None,
        help="CSV file(s) with columns: cutoff_hz,resonance_k,freq_hz,input_amp,"
             "sampling_rate,num_samples,time_s,output_v",
    )
    parser.add_argument(
        "--models", dest="model", nargs="+", default=None,
        help="model name(s) matching --input order",
    )
    parser.add_argument(
        "--output", type=Path, default=None,
        help="output image path",
    )
    parser.add_argument(
        "--show", action="store_true",
        help="show interactive window",
    )
    parser.add_argument(
        "--k", type=float, default=0.0,
        help="resonance k value to plot (default: 0.0)",
    )


def default_input_paths(build_dir):
    return [build_dir / "results" / "nonlinear_harmonic_evolution" / "spice.csv"]


def default_model_names():
    return ["spice"]


def default_output_path(build_dir):
    return build_dir / "results" / "nonlinear_harmonic_evolution" / "Figure_8.png"


# ── Harmonic analysis ─────────────────────────────────────────────────────────

def _measure_harmonics(signal, fs, fundamental, n_harmonics=_N_HARMONICS,
                       bin_width=_BIN_WIDTH):
    """Return amplitude of each harmonic H1..n via windowed FFT peak picking."""
    N = len(signal)
    window = get_window("hann", N)
    spectrum = np.fft.rfft(signal * window)
    # Two-sided to one-sided: multiply by 2, normalise by window sum
    mag = np.abs(spectrum) * 2.0 / window.sum()
    df  = fs / N

    amplitudes = []
    for h in range(1, n_harmonics + 1):
        f_h = fundamental * h
        if f_h >= fs / 2.0:
            amplitudes.append(np.nan)
            continue
        center = int(round(f_h / df))
        lo = max(1, center - bin_width)
        hi = min(len(mag) - 1, center + bin_width)
        amplitudes.append(float(np.max(mag[lo:hi + 1])))

    return amplitudes   # length n_harmonics, each is linear amplitude


def _analyze_model_df(df, resonance_k, n_harmonics=_N_HARMONICS):
    """Compute harmonic levels normalised to input amplitude for compute_metrics.

    Returns (amp_arr, abs_db_mat) where abs_db_mat[i, h] =
    20*log10(H_{h+1} / input_amp[i]).  Normalising to input amplitude (not H1)
    directly measures how much harmonic distortion each model generates per
    unit of input, so differences in saturation stage count show up clearly.
    """
    mask = np.isclose(df["resonance_k"].values, resonance_k, atol=1e-6)
    df_k = df[mask]
    if df_k.empty:
        return None, None

    fs = float(df_k["sampling_rate"].iloc[0])
    fundamental = float(df_k["freq_hz"].iloc[0])

    amps = sorted(df_k["input_amp"].unique())
    amp_arr = []
    abs_db_mat = []

    for amp in amps:
        seg = df_k[np.isclose(df_k["input_amp"].values, amp, atol=1e-9)]
        signal = seg["output_v"].to_numpy(dtype=np.float64)
        h_amps = _measure_harmonics(signal, fs, fundamental, n_harmonics)
        row = []
        for a in h_amps:
            if np.isnan(a) or a <= 0:
                row.append(np.nan)
            else:
                row.append(20.0 * np.log10(a / amp))
        amp_arr.append(amp)
        abs_db_mat.append(row)

    return np.array(amp_arr), np.array(abs_db_mat)


def compute_metrics(dfs, resonance_k=0.0):
    """Return per-harmonic RMSE of H2–H9 harmonic distortion vs SPICE (dB).

    Harmonic levels are normalised to input amplitude (dB re input), not to H1,
    so differences in saturation stage count are not cancelled by H1 compression.
    Reports one RMSE value per harmonic order, across all common amplitude points.

    Returns {} when SPICE is absent or has no valid measurements at resonance_k.
    """
    if "spice" not in dfs:
        return {}
    spice_amps, spice_db_mat = _analyze_model_df(dfs["spice"], resonance_k)
    if spice_amps is None or len(spice_amps) == 0:
        return {}

    results = {}
    for model_name, df in dfs.items():
        if model_name == "spice":
            continue
        model_amps, model_db_mat = _analyze_model_df(df, resonance_k)
        if model_amps is None or len(model_amps) == 0:
            continue

        # Compare only at amplitude values present in both datasets.
        s_r = np.round(spice_amps, 8)
        m_r = np.round(model_amps, 8)
        common = np.intersect1d(s_r, m_r)
        if len(common) == 0:
            continue
        s_mask = np.isin(s_r, common)
        m_mask = np.isin(m_r, common)

        # Error matrix: shape (n_common, 8) for H2..H9
        s_vals = spice_db_mat[s_mask, 1:9]
        m_vals = model_db_mat[m_mask, 1:9]
        valid  = np.isfinite(s_vals) & np.isfinite(m_vals)
        err    = np.where(valid, m_vals - s_vals, np.nan)

        row = {}
        for h_idx, h_num in enumerate(range(2, _N_HARMONICS + 1)):
            col = err[:, h_idx]
            finite = col[np.isfinite(col)]
            if len(finite):
                row[f"H{h_num} RMSE (dB)"] = float(np.sqrt(np.mean(finite ** 2)))
        if row:
            results[model_name] = row
    return results


def _analyze_model_csv(csv_path, resonance_k, n_harmonics=_N_HARMONICS):
    """
    Read a model CSV, filter by resonance_k, and return:
      amps        : sorted array of input_amp values
      rel_db_mat  : (n_amps, n_harmonics) array, dB relative to H1
    """
    df = pd.read_csv(csv_path)

    # Tolerance for float comparison of resonance_k
    mask = np.isclose(df["resonance_k"].values, resonance_k, atol=1e-6)
    df_k = df[mask]
    if df_k.empty:
        available = sorted(df["resonance_k"].unique())
        raise ValueError(
            f"resonance_k={resonance_k} not found in {csv_path}. "
            f"Available: {available}"
        )

    fs       = float(df_k["sampling_rate"].iloc[0])
    fundamental = float(df_k["freq_hz"].iloc[0])

    amps = sorted(df_k["input_amp"].unique())
    amp_arr    = []
    rel_db_mat = []

    for amp in amps:
        seg = df_k[np.isclose(df_k["input_amp"].values, amp, atol=1e-9)]
        signal = seg["output_v"].to_numpy(dtype=np.float64)

        h_amps = _measure_harmonics(signal, fs, fundamental, n_harmonics)
        h1 = h_amps[0] if h_amps[0] and not np.isnan(h_amps[0]) and h_amps[0] > 0 else np.nan

        rel_db = []
        for a in h_amps:
            if np.isnan(a) or np.isnan(h1) or a <= 0:
                rel_db.append(np.nan)
            else:
                rel_db.append(20.0 * np.log10(a / h1))

        amp_arr.append(amp)
        rel_db_mat.append(rel_db)

    return np.array(amp_arr), np.array(rel_db_mat)


# ── Plot ──────────────────────────────────────────────────────────────────────

def plot(input_files, model_names, output_path, args):
    from math import ceil
    resonance_k  = args.k
    n_models     = len(input_files)
    n_harmonics  = _N_HARMONICS
    n_cols       = 1 if n_models == 1 else 2
    n_rows       = ceil(n_models / n_cols)
    fig, axes_2d = plt.subplots(
        n_rows, n_cols,
        figsize=multi_panel_figsize(n_rows, n_cols),
        sharex=True,
        squeeze=False,
    )
    axes_flat = axes_2d.flatten()

    # Hide unused cells when n_models is odd
    for idx in range(n_models, n_rows * n_cols):
        axes_flat[idx].set_visible(False)

    for ax, csv_path, model_name in zip(axes_flat, input_files, model_names):
        style = get_model_style(model_name)
        ax.set_title(style["label"])

        try:
            amp_arr, rel_db_mat = _analyze_model_csv(csv_path, resonance_k, n_harmonics)
        except Exception as exc:
            ax.text(0.5, 0.5, str(exc), transform=ax.transAxes,
                    ha="center", va="center", fontsize=6, color="red")
            ax.set_ylabel("Magnitude (dB)")
            continue

        for h_idx in range(1, n_harmonics):   # H2..H9
            h_num    = h_idx + 1
            color    = _HARMONIC_COLORS[h_idx - 1]
            label    = f"H{h_num}"
            ax.plot(amp_arr, rel_db_mat[:, h_idx],
                    color=color, linestyle=harmonic_linestyle(h_num), label=label, alpha=1.0)

        ax.set_ylim(-45, 5)
        ax.set_ylabel("Magnitude (dB)")
        ax.tick_params(labelbottom=True)
        ax.grid(True, which="both", alpha=0.3)
        if model_name == "spice":
            ax.legend(loc="upper right", ncol=ceil((n_harmonics - 1) / 2),
                      frameon=False, fontsize=8)

    for col in range(n_cols):
        for row in range(n_rows - 1, -1, -1):
            idx = row * n_cols + col
            if idx < n_models:
                axes_2d[row][col].set_xlabel("Input Amplitude (V)")
                break

    first_df = pd.read_csv(input_files[0])
    cutoff_hz  = float(first_df["cutoff_hz"].iloc[0])
    input_freq = float(first_df["freq_hz"].iloc[0])
    fs_hz      = float(first_df["sampling_rate"].iloc[0])
    caption = "" if args.no_caption else compose_caption(
        args.figure_label,
        "Fig. 8.",
        "Nonlinear harmonic structure versus input level relative to the "
        "reference ladder filter circuit simulated in SPICE, "
        f"comparing {format_model_labels(model_names)}. Measured for a "
        f"{input_freq:.1f}-Hz sawtooth input to show how individual harmonics "
        f"grow with input level at cut-off {cutoff_hz:.0f} Hz, resonance k = "
        f"{resonance_k:.4g}, and sampling rate {fs_hz/1000:.0f} kHz."
    )
    caption_bottom = 0.20 if n_models == 1 else 0.12
    caption_y = 0.018 if n_models == 1 else 0.018
    fig.tight_layout(rect=[0, caption_bottom, 1, 1], h_pad=1.5)
    if n_models == 1:
        draw_caption(
            fig,
            caption,
            width=88,
            fontsize=9,
            bottom_margin=caption_bottom,
            y=caption_y,
            x=0.01,
        )
    else:
        draw_multi_panel_caption(fig, caption, width=120)

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=200)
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

    from testbench.plot import print_metrics
    print_metrics(
        "nonlinear_harmonic_evolution",
        f"H2–H{_N_HARMONICS} per-harmonic RMSE vs SPICE at k={args.k:.4g}",
        compute_metrics(dfs, resonance_k=args.k),
    )
