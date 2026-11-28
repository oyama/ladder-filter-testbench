# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""
Harmonic spectra plot — Farina (2000) ESS deconvolution.

One subplot per model, tiled vertically. Each subplot shows H1..H5
magnitude (dB) vs. output frequency on a log scale.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd
import scipy.signal as sig_mod

from testbench.plot import (
    HARMONIC_COLORS,
    apply_plot_style,
    default_case_input_paths,
    default_case_output_path,
    get_model_style,
    harmonic_linestyle,
    multi_panel_figsize,
    paper_layout,
)
# ESS parameters — imported from the SPICE script that generates the data
from testbench.spice.case_nonlinear_harmonic_spectra import (
    DURATION as _DURATION,
    F_END as _F_END,
    F_START as _F_START,
    FS as _FS,
)


REPORT_DESCRIPTION = "H2-H9 per-harmonic RMSE vs SPICE (linear level, H1-normalized)"

_CASE_NAME = "nonlinear_harmonic_spectra"
_FIGURE_NUM = 6

_N_HARM = 10
_WINDOW_SZ = 32768
_DB_FLOOR = -90.0


def add_arguments(parser):
    parser.add_argument(
        "--input",
        type=Path,
        nargs="+",
        default=None,
        help="CSV file(s) with columns output_v",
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


# ── Sweep parameters ─────────────────────────────────────────────────────────

_SWEEP_COLUMNS = ("duration_s", "f_start_hz", "f_end_hz")


def _ess_params(df, label):
    """Return (fs, duration, f_start, f_end) for the sweep recorded in df.

    The inverse filter must match the sweep that was actually played, so the
    parameters are read from the CSV. CSVs written before those columns existed
    are accepted only when their length matches the default sweep, and are
    flagged, because their start/end frequencies cannot be recovered.
    """
    fs = float(df["sampling_rate"].iloc[0]) if "sampling_rate" in df.columns else _FS
    # The deconvolution treats output_v as one sweep. A CSV holding several
    # (e.g. built with the SPICE driver's --append) would be analysed as neither.
    constant = [c for c in ("sampling_rate", "num_samples", *_SWEEP_COLUMNS) if c in df.columns]
    varying = [c for c in constant if df[c].nunique() != 1]
    if varying or ("num_samples" in df.columns and len(df) != int(df["num_samples"].iloc[0])):
        raise ValueError(
            f"{label}: CSV does not hold exactly one sweep "
            f"({len(df)} rows; varying columns: {varying or 'none'}). Regenerate it with --force."
        )
    if all(column in df.columns for column in _SWEEP_COLUMNS):
        duration, f_start, f_end = (float(df[column].iloc[0]) for column in _SWEEP_COLUMNS)
        return fs, duration, f_start, f_end

    expected_rows = int(_DURATION * fs)
    if len(df) != expected_rows:
        raise ValueError(
            f"{label}: CSV has no sweep metadata and {len(df)} samples, but the default "
            f"{_DURATION:g} s sweep at {fs:g} Hz has {expected_rows}. It was generated "
            "with a non-default --duration; regenerate it with --force."
        )
    f_end = min(_F_END, fs * 0.45)
    print(
        f"[{_CASE_NAME}] WARN: {label} has no sweep metadata; assuming the default sweep "
        f"({_F_START:g} Hz to {f_end:g} Hz, {_DURATION:g} s). Regenerate with --force if "
        "--f-start or --f-end was used.",
        file=sys.stderr,
    )
    return fs, _DURATION, _F_START, f_end


# ── ESS / inverse filter ──────────────────────────────────────────────────────


def _make_ess(duration, f0, f1, fs, n_samples=None):
    # n_samples comes from the recorded signal: int(duration * fs) can be one
    # sample short when duration has been through a float32 round trip.
    N = int(duration * fs) if n_samples is None else int(n_samples)
    t = np.arange(N) / fs
    L = duration / np.log(f1 / f0)
    phi = 2.0 * np.pi * f0 * L * (np.exp(t / L) - 1.0)
    return np.sin(phi), L


def _make_inverse_filter(ess, L, fs):
    N = len(ess)
    t_rev = np.arange(N) / fs
    inv = ess[::-1] * np.exp(-t_rev / L)
    inv /= np.max(np.abs(inv))
    return inv


# ── Harmonic extraction ───────────────────────────────────────────────────────


def _extract_harmonics(output_sig, fs, duration, f0, f1, n_harmonics, window_size):
    """Farina (2000) ESS deconvolution.  Returns {n: (freq_hz_array, mag_db_array)}.

    Convolves output_sig with the time-reversed, amplitude-decayed inverse
    filter to obtain a full IR.  Harmonic IR segments are then located using
    the theoretical time offsets (H_n sits L*ln(n) seconds before H1), windowed
    with an asymmetric Tukey-like window (short flat section on the left,
    raised-cosine taper on both edges), and FFT'd.  Each harmonic n is mapped
    to its output-frequency axis (f_in * n) and normalised so that the H1 peak
    equals 0 dB.

    The asymmetric window respects the physics of each harmonic IR: sharp
    attack on the left and a long filter ring-down decaying to the right.
    Window boundaries are chosen conservatively to avoid bleeding from the
    neighbouring harmonic.
    """
    ess, L = _make_ess(duration, f0, f1, fs, n_samples=len(output_sig))
    inv = _make_inverse_filter(ess, L, fs)
    ir_full = sig_mod.fftconvolve(output_sig, inv, mode="full")

    # H1 theoretical peak position
    n_out = len(output_sig)
    theory = n_out - 1
    half_s = int(0.5 * fs)
    s_h = max(0, theory - half_s)
    e_h = min(len(ir_full), theory + half_s)
    peak_idx = s_h + int(np.argmax(np.abs(ir_full[s_h:e_h])))

    # Harmonic peak positions: H_n is L*ln(n) seconds before H1
    peak_pos = {}
    for n in range(1, n_harmonics + 2):
        dt_n = L * np.log(n) if n > 1 else 0.0
        peak_pos[n] = peak_idx - int(dt_n * fs)

    # H1 boundary (midpoint between H1 and H2, used to limit H2 right edge)
    dt_h2 = L * np.log(2)
    h2_pos = peak_idx - int(dt_h2 * fs)
    h1_boundary = (peak_idx + h2_pos) // 2

    # Common input-frequency grid (up to f1/n_harmonics)
    f_in_max = f1 / n_harmonics
    f_in = np.logspace(np.log10(f0), np.log10(f_in_max), 600)

    results = {}

    # Each harmonic IR has an inherently asymmetric shape: a sharp attack on the
    # left and a long filter ringdown decaying to the right.  The window must
    # respect this asymmetry — a symmetric window (e.g. pure Hann centred on the
    # peak) fails because it either cuts the ringdown too short or reaches into
    # the adjacent harmonic on the right.
    #
    # Left side: at most 1024 samples with a 256-sample raised-cosine taper;
    # the remainder is flat.  Extending further left adds only noise.
    #
    # Right side: bounded per case below to avoid crossing into H(n-1).
    win_left = min(1024, window_size // 8)

    for n in range(1, n_harmonics + 1):
        p = peak_pos[n]

        if n == 1:
            # No harmonic to the right; use H1–H2 spacing as proxy.
            sep = peak_pos[1] - peak_pos[2]
            win_right = int(sep * 0.95)
        elif n == 2:
            # Bounded by the H1–H2 midpoint to stay clear of H1's ringdown.
            win_right = max(0, h1_boundary - p)
        else:
            # 90 % of the left-neighbour spacing, which is narrower than the
            # right-neighbour spacing — conservative guard against H(n-1).
            sep = peak_pos[n] - peak_pos[n + 1]
            win_right = int(sep * 0.90)

        win_right = max(0, win_right)
        s = max(0, p - win_left)
        e = min(len(ir_full), p + win_right)
        win_len = e - s

        if win_len < 256:
            continue

        ir_seg = ir_full[s:e]
        peak_in_seg = p - s

        # Asymmetric Tukey-like window: raised-cosine tapers at both edges,
        # flat in the middle.
        win = np.ones(win_len)
        n_left = min(256, peak_in_seg)
        if n_left > 1:
            win[:n_left] = 0.5 * (1.0 - np.cos(np.pi * np.arange(n_left) / n_left))
        n_right = max(int(win_len * 0.10), 256)
        n_right = min(n_right, win_len - peak_in_seg)
        if n_right > 1:
            ts = win_len - n_right
            win[ts:] = 0.5 * (1.0 + np.cos(np.pi * np.arange(n_right) / n_right))

        nfft = max(win_len * 4, window_size * 4)
        spec = np.fft.rfft(ir_seg * win, n=nfft)
        f_axis = np.fft.rfftfreq(nfft, 1.0 / fs)
        mag = np.abs(spec)

        f_query = f_in * n
        valid = f_query <= f_axis[-1]
        mag_interp = np.interp(f_query, f_axis, mag)
        mag_db = 20.0 * np.log10(mag_interp + 1e-30)
        mag_db[~valid] = np.nan

        results[n] = (f_in * n, mag_db)

    # Normalize so H1 peak = 0 dB
    if 1 in results:
        _, h1_db = results[1]
        finite = np.isfinite(h1_db)
        if np.any(finite):
            ref = np.nanmax(h1_db[finite])
            results = {n: (f, m - ref) for n, (f, m) in results.items()}

    return results


# ── Metrics ───────────────────────────────────────────────────────────────────


def compute_metrics(dfs, reference_model="spice"):
    """Return per-harmonic RMSE of H2–H9 magnitude vs reference in linear H1-normalized units.

    Uses Farina (2000) deconvolution on each model's output_v, then compares
    each harmonic at the intersection of its valid (finite) frequency ranges.
    The spectra are plotted in dB, but the summary metric converts those
    H1-normalized levels back to linear amplitude so weak harmonics contribute
    proportionally less to the RMSE. Returns {} when the reference is absent.
    """
    if reference_model not in dfs:
        return {}

    def _get_spectra(df, label):
        fs, duration, f_start, f_end = _ess_params(df, label)
        output_v = df["output_v"].to_numpy(dtype=np.float64)
        return _extract_harmonics(output_v, fs, duration, f_start, f_end, _N_HARM, _WINDOW_SZ)

    spice_spectra = _get_spectra(dfs[reference_model], reference_model)
    if not spice_spectra:
        return {}

    results = {}
    for model_name, df in dfs.items():
        if model_name == reference_model:
            continue
        model_spectra = _get_spectra(df, model_name)
        row = {}
        for n in range(2, 10):  # H2..H9
            if n not in spice_spectra or n not in model_spectra:
                continue
            sf, sm = spice_spectra[n]
            mf, mm = model_spectra[n]
            s_valid = np.isfinite(sm)
            m_valid = np.isfinite(mm)
            if not np.any(s_valid) or not np.any(m_valid):
                continue
            f_lo = max(sf[s_valid][0], mf[m_valid][0])
            f_hi = min(sf[s_valid][-1], mf[m_valid][-1])
            if f_lo >= f_hi:
                continue
            f_grid = np.logspace(np.log10(f_lo), np.log10(f_hi), 100)
            s_interp = np.interp(f_grid, sf[s_valid], sm[s_valid])
            m_interp = np.interp(f_grid, mf[m_valid], mm[m_valid])
            s_linear = 10.0 ** (s_interp / 20.0)
            m_linear = 10.0 ** (m_interp / 20.0)
            err = m_linear - s_linear
            row[f"H{n} RMSE (lin, H1=1)"] = float(np.sqrt(np.mean(err**2)))
        if row:
            results[model_name] = row
    return results


# ── Plotting ───────────────────────────────────────────────────────────────────


def _plot_spectra(ax, spectra, n_harmonics):
    """Draw H1..N on `ax`."""
    for n in range(1, n_harmonics + 1):
        if n not in spectra:
            continue
        freqs, mag_db = spectra[n]
        valid = np.isfinite(mag_db) & (mag_db > _DB_FLOOR)
        if not np.any(valid):
            continue

        if n == 1:
            color = "0.35"
            ls = "solid"
        else:
            color = HARMONIC_COLORS[n - 2]
            ls = harmonic_linestyle(n)

        lw = 0.5
        alpha = 1.0 if n == 1 else 0.9

        ax.semilogx(
            freqs[valid],
            mag_db[valid],
            linestyle=ls,
            color=color,
            linewidth=lw,
            alpha=alpha,
            label=f"H{n}",
        )


def run(args, root_dir, build_dir):
    apply_plot_style(paper=True)
    import math

    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model if args.model is not None else default_model_names()

    if len(input_files) != len(model_names):
        raise ValueError("--input and --models must have the same number of entries")

    output_file = args.output if args.output is not None else default_output_path(build_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    n = len(model_names)
    n_cols = 2
    n_rows = math.ceil(n / n_cols)

    fig, axes_2d = plt.subplots(
        n_rows,
        n_cols,
        figsize=multi_panel_figsize(n_rows, n_cols, paper=True, panel_height=1.0),
        dpi=400,
        squeeze=False,
    )
    axes_flat = axes_2d.flatten()

    legend_ax = None
    if n % n_cols != 0:
        legend_ax = axes_flat[n]
        legend_ax.set_axis_off()
        for idx in range(n + 1, n_rows * n_cols):
            axes_flat[idx].set_visible(False)

    dfs = {}
    for input_file, model_name in zip(input_files, model_names):
        dfs[model_name] = pd.read_csv(input_file)

    for ax, input_file, model_name in zip(axes_flat, input_files, model_names):
        df = dfs[model_name]

        # The inverse filter is rebuilt from the sweep recorded in the CSV
        # (f_end is stored after the generators' 0.45 * fs cap).
        fs, duration, f_start, f_end = _ess_params(df, model_name)
        output_v = df["output_v"].to_numpy(dtype=np.float64)
        spectra = _extract_harmonics(output_v, fs, duration, f_start, f_end, _N_HARM, _WINDOW_SZ)

        style = get_model_style(model_name)
        _plot_spectra(ax, spectra, _N_HARM)

        ax.set_title(style["label"])
        ax.set_xlim(100, 10000)
        ax.set_ylim(_DB_FLOOR + 5, 5)
        ax.set_xticks([100, 1000, 10000])
        ax.set_xticklabels(["100", "1k", "10k"])
        ax.grid(True, which="both")

    for idx, ax in enumerate(axes_flat[:n]):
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
            if idx < n:
                axes_2d[row][col].set_xlabel("Frequency (Hz)")
                break

    handles = [
        Line2D(
            [0],
            [0],
            color=("0.35" if h == 1 else HARMONIC_COLORS[h - 2]),
            linestyle=("solid" if h == 1 else harmonic_linestyle(h)),
            linewidth=0.5,
            label=f"H{h}",
        )
        for h in range(1, _N_HARM + 1)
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
            ncol=_N_HARM,
            frameon=False,
            handlelength=1.5,
            columnspacing=0.5,
            handletextpad=0.3,
            bbox_to_anchor=(0.5, 1.0),
        )
        fig.subplots_adjust(top=0.88)
    fig.savefig(output_file, dpi=400)
    print(f"wrote: {output_file}")

    from testbench.plot import (
        prepend_metric_summary,
        print_metrics,
        summarize_harmonic_metrics_percent,
    )

    metrics = prepend_metric_summary(
        compute_metrics(dfs),
        "Table Spectra (% H1)",
        summarize_harmonic_metrics_percent,
    )
    print_metrics("nonlinear_harmonic_spectra", "H2–H9 magnitude deviation vs SPICE", metrics)

    if args.show:
        plt.show()
    else:
        plt.close(fig)
