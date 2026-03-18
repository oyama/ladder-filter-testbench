"""
Harmonic spectra plot — Farina (2000) ESS deconvolution.

One subplot per model, tiled vertically. Each subplot shows H1..H5
magnitude (dB) vs. output frequency on a log scale.
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy.signal as sig_mod

from testbench.plot import apply_plot_style, get_model_style


apply_plot_style()
mpl.rcParams.update(
    {
        "axes.titlesize": 11,
        "legend.fontsize": 9,
        "lines.linewidth": 1.2,
    }
)

# ── ESS parameters (must match testbench/spice and src/tests) ─────────────────
_FS         = 48000.0 * 8  # 384 kHz
_DURATION   = 2.0
_F_START    = 20.0
_F_END      = 100000.0
_N_HARM     = 10
_WINDOW_SZ  = 32768
_DB_FLOOR   = -90.0

# Harmonic colors: odd=blue family, even=orange family
_COLORS_ODD  = ["#1f77b4", "#2ca02c", "#9467bd", "#8c564b", "#e377c2"]
_COLORS_EVEN = ["#ff7f0e", "#d62728", "#bcbd22", "#17becf", "#7f7f7f"]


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
        help="model name(s), e.g. spice dangelo2014 juce",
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
    return [build_dir / "results" / "nonlinear_harmonic_spectra" / "spice.csv"]


def default_model_names():
    return ["spice"]


def default_output_path(build_dir):
    return build_dir / "results" / "nonlinear_harmonic_spectra" / "Figure_6.png"


# ── ESS / inverse filter ──────────────────────────────────────────────────────

def _make_ess(duration, f0, f1, fs):
    N   = int(duration * fs)
    t   = np.arange(N) / fs
    L   = duration / np.log(f1 / f0)
    phi = 2.0 * np.pi * f0 * L * (np.exp(t / L) - 1.0)
    return np.sin(phi), L


def _make_inverse_filter(ess, L, fs):
    N     = len(ess)
    t_rev = np.arange(N) / fs
    inv   = ess[::-1] * np.exp(-t_rev / L)
    inv  /= np.max(np.abs(inv))
    return inv


# ── Harmonic extraction ───────────────────────────────────────────────────────

def _extract_harmonics(output_sig, fs, duration, f0, f1, n_harmonics, window_size):
    """Farina (2000) deconvolution — returns dict {n: (freq_hz_array, mag_db_array)}."""
    ess, L   = _make_ess(duration, f0, f1, fs)
    inv      = _make_inverse_filter(ess, L, fs)
    ir_full  = sig_mod.fftconvolve(output_sig, inv, mode="full")

    # H1 theoretical peak position
    n_out    = len(output_sig)
    theory   = n_out - 1
    half_s   = int(0.5 * fs)
    s_h      = max(0, theory - half_s)
    e_h      = min(len(ir_full), theory + half_s)
    peak_idx = s_h + int(np.argmax(np.abs(ir_full[s_h:e_h])))

    # Harmonic peak positions: H_n is L*ln(n) seconds before H1
    peak_pos = {}
    for n in range(1, n_harmonics + 2):
        dt_n = L * np.log(n) if n > 1 else 0.0
        peak_pos[n] = peak_idx - int(dt_n * fs)

    # H1 boundary (midpoint between H1 and H2, used to limit H2 right edge)
    dt_h2       = L * np.log(2)
    h2_pos      = peak_idx - int(dt_h2 * fs)
    h1_boundary = (peak_idx + h2_pos) // 2

    # Common input-frequency grid (up to f1/n_harmonics)
    f_in_max = f1 / n_harmonics
    f_in     = np.logspace(np.log10(f0), np.log10(f_in_max), 600)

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

        ir_seg      = ir_full[s:e]
        peak_in_seg = p - s

        # Asymmetric Tukey-like window: raised-cosine tapers at both edges,
        # flat in the middle.
        win = np.ones(win_len)
        n_left = min(256, peak_in_seg)
        if n_left > 1:
            win[:n_left] = 0.5 * (1.0 - np.cos(
                np.pi * np.arange(n_left) / n_left))
        n_right = max(int(win_len * 0.10), 256)
        n_right = min(n_right, win_len - peak_in_seg)
        if n_right > 1:
            ts = win_len - n_right
            win[ts:] = 0.5 * (1.0 + np.cos(
                np.pi * np.arange(n_right) / n_right))

        nfft   = max(win_len * 4, window_size * 4)
        spec   = np.fft.rfft(ir_seg * win, n=nfft)
        f_axis = np.fft.rfftfreq(nfft, 1.0 / fs)
        mag    = np.abs(spec)

        f_query    = f_in * n
        valid      = f_query <= f_axis[-1]
        mag_interp = np.interp(f_query, f_axis, mag)
        mag_db     = 20.0 * np.log10(mag_interp + 1e-30)
        mag_db[~valid] = np.nan

        results[n] = (f_in * n, mag_db)

    # Normalize so H1 peak = 0 dB
    if 1 in results:
        _, h1_db = results[1]
        finite   = np.isfinite(h1_db)
        if np.any(finite):
            ref     = np.nanmax(h1_db[finite])
            results = {n: (f, m - ref) for n, (f, m) in results.items()}

    return results


# ── Metrics ───────────────────────────────────────────────────────────────────

def compute_metrics(dfs):
    """Return per-harmonic RMSE of H2–H10 magnitude vs SPICE (dB).

    Uses Farina (2000) deconvolution on each model's output_v, then compares
    each harmonic at the intersection of its valid (finite) frequency ranges.
    Reports one RMSE value per harmonic order.  Returns {} when SPICE is absent.
    """
    if "spice" not in dfs:
        return {}

    def _get_spectra(df):
        fs = float(df["sampling_rate"].iloc[0]) if "sampling_rate" in df.columns else _FS
        f_end = min(_F_END, fs * 0.45)
        output_v = df["output_v"].to_numpy(dtype=np.float64)
        return _extract_harmonics(output_v, fs, _DURATION, _F_START, f_end, _N_HARM, _WINDOW_SZ)

    spice_spectra = _get_spectra(dfs["spice"])
    if not spice_spectra:
        return {}

    results = {}
    for model_name, df in dfs.items():
        if model_name == "spice":
            continue
        model_spectra = _get_spectra(df)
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
            err = m_interp - s_interp
            row[f"H{n} RMSE (dB)"] = float(np.sqrt(np.mean(err ** 2)))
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

        is_odd = (n % 2 != 0)
        if is_odd:
            color = _COLORS_ODD[((n - 1) // 2) % len(_COLORS_ODD)]
            ls    = "-"
        else:
            color = _COLORS_EVEN[((n - 2) // 2) % len(_COLORS_EVEN)]
            ls    = "--"

        lw    = 1.8 if n == 1 else (1.3 if n <= 4 else 0.9)
        alpha = 1.0 if n <= 4 else 0.6

        ax.semilogx(
            freqs[valid], mag_db[valid],
            linestyle=ls, color=color,
            linewidth=lw, alpha=alpha,
            label=f"H{n}",
        )


def run(args, root_dir, build_dir):
    import math

    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model if args.model is not None else default_model_names()

    if len(input_files) != len(model_names):
        raise ValueError("--input and --models must have the same number of entries")

    output_file = args.output if args.output is not None else default_output_path(build_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    n      = len(model_names)
    n_cols = 2
    n_rows = math.ceil(n / n_cols)

    fig, axes_2d = plt.subplots(
        n_rows, n_cols,
        figsize=(14, 3.5 * n_rows),
        dpi=200,
        squeeze=False,
    )
    axes_flat = axes_2d.flatten()

    # Hide unused cells (when n is odd)
    for idx in range(n, n_rows * n_cols):
        axes_flat[idx].set_visible(False)

    dfs = {}
    for input_file, model_name in zip(input_files, model_names):
        dfs[model_name] = pd.read_csv(input_file)

    for ax, input_file, model_name in zip(axes_flat, input_files, model_names):
        df = dfs[model_name]

        # Read ESS parameters from CSV metadata if available, else use defaults.
        # Cap f_end at 45 % of Nyquist to match the C++ write_csv capping logic,
        # so the inverse filter matches the ESS actually recorded in the CSV.
        fs       = float(df["sampling_rate"].iloc[0]) if "sampling_rate" in df.columns else _FS
        f_end    = min(_F_END, fs * 0.45)
        output_v = df["output_v"].to_numpy(dtype=np.float64)

        spectra = _extract_harmonics(
            output_v, fs, _DURATION, _F_START, f_end, _N_HARM, _WINDOW_SZ
        )

        style = get_model_style(model_name)
        _plot_spectra(ax, spectra, _N_HARM)

        ax.set_title(style["label"])
        ax.set_xlim(100, 10000)
        ax.set_ylim(_DB_FLOOR + 5, 5)
        ax.set_ylabel("Magnitude (dB)")
        ax.set_xticks([100, 1000, 10000])
        ax.set_xticklabels(["100", "1000", "10000"])
        if model_name == "spice":
            ax.legend(loc="upper right", ncol=5, fontsize=8)
        ax.grid(True, which="both")

    # Set x-label on the bottom visible subplot of each column
    for col in range(n_cols):
        for row in range(n_rows - 1, -1, -1):
            idx = row * n_cols + col
            if idx < n:
                axes_2d[row][col].set_xlabel("Frequency (Hz)")
                break

    caption = (
        "Fig. 6. Harmonic-spectrum accuracy across harmonic order and "
        "frequency. Measured with a logarithmic sine-sweep input at cutoff "
        "1 kHz, resonance k = 4.0, input amplitude 0.1 V, and sampling "
        "rate 384 kHz."
    )

    plt.figtext(
        0.08,
        0.01,
        caption,
        wrap=True,
        horizontalalignment="left",
        fontsize=9,
        linespacing=1.4,
    )

    plt.subplots_adjust(bottom=0.10 / n_rows + 0.04, hspace=0.28, wspace=0.18)
    fig.savefig(output_file, dpi=200, bbox_inches="tight")
    print(f"wrote: {output_file}")

    from testbench.plot import print_metrics
    print_metrics("nonlinear_harmonic_spectra", "H2–H9 magnitude deviation vs SPICE",
                  compute_metrics(dfs))

    if args.show:
        plt.show()
    else:
        plt.close(fig)
