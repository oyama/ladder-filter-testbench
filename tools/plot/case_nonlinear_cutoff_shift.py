from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from tools.plot import get_model_style


mpl.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
        "mathtext.fontset": "dejavuserif",
        "font.size": 11,
        "axes.labelsize": 11,
        "axes.titlesize": 12,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.fontsize": 10,
        "lines.linewidth": 1.0,
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "xtick.minor.width": 0.6,
        "ytick.minor.width": 0.6,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "grid.linewidth": 0.5,
        "grid.alpha": 0.3,
        "legend.frameon": False,
        "figure.autolayout": False,
    }
)

VT = 0.026  # BJT thermal voltage ~26 mV


def add_arguments(parser):
    parser.add_argument(
        "--input",
        type=Path,
        nargs="+",
        default=None,
        help="CSV file(s) with columns freq_hz, input_amp, gain_db",
    )
    parser.add_argument(
        "--model-name",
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
    return [build_dir / "results" / "nonlinear_cutoff_shift" / "spice.csv"]


def default_model_names():
    return ["spice"]


def default_output_path(build_dir):
    return build_dir / "results" / "nonlinear_cutoff_shift" / "Figure_5.png"


def _find_peak(freqs, gains, window=11):
    """Find resonance peak frequency using a quadratic fit in log-frequency space.

    Returns (NaN, NaN) when no distinct resonance peak is found — e.g. when
    large-signal compression flattens the response into a monotone slope with
    no local maximum. This lets callers distinguish "peak exists" from "no peak".
    """
    valid = ~np.isnan(gains)
    if not np.any(valid):
        return np.nan, np.nan

    peak_idx = int(np.nanargmax(gains))

    half = window // 2
    lo = max(0, peak_idx - half)
    hi = min(len(freqs), peak_idx + half + 1)

    lf = np.log10(freqs[lo:hi])
    g = gains[lo:hi]
    mask = ~np.isnan(g)

    if mask.sum() < 3:
        return np.nan, np.nan

    coeffs = np.polyfit(lf[mask], g[mask], 2)
    a, b = coeffs[0], coeffs[1]

    # A valid resonance peak requires a concave-down parabola (a < 0) whose
    # vertex falls strictly within the full sweep range (not at the boundary).
    if a >= 0:
        return np.nan, np.nan

    lf_peak = -b / (2.0 * a)
    lf_lo = np.log10(freqs[0])
    lf_hi = np.log10(freqs[-1])
    if not (lf_lo < lf_peak < lf_hi):
        return np.nan, np.nan

    return 10.0 ** lf_peak, float(np.polyval(coeffs, lf_peak))


def _compute_peaks(df):
    """For each (input_amp, freq_hz) group, derive gain from the steady-state
    time series, then find the resonance peak across frequencies."""
    amps = np.sort(df["input_amp"].unique())
    peak_freqs = []
    peak_dbs = []

    for amp in amps:
        amp_group = df[df["input_amp"] == amp]
        freqs_list = np.sort(amp_group["freq_hz"].unique())
        gains = []

        for freq_hz in freqs_list:
            out_v = amp_group[amp_group["freq_hz"] == freq_hz]["output_v"].to_numpy()
            if len(out_v) < 4:
                gains.append(np.nan)
                continue
            amplitude_out = (out_v.max() - out_v.min()) / 2.0
            if amplitude_out > 0.0:
                gains.append(20.0 * np.log10(amplitude_out / amp))
            else:
                gains.append(np.nan)

        pf, pd = _find_peak(freqs_list, np.array(gains))
        peak_freqs.append(pf)
        peak_dbs.append(pd)

    return amps, np.array(peak_freqs), np.array(peak_dbs)


def run(args, root_dir, build_dir):
    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model_name if args.model_name is not None else default_model_names()

    if len(input_files) != len(model_names):
        raise ValueError("--input and --model-name must have the same number of entries")

    output_file = args.output if args.output is not None else default_output_path(build_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    fig, (ax_pf, ax_pd) = plt.subplots(2, 1, figsize=(6, 5), dpi=200)

    for input_file, model_name in zip(input_files, model_names):
        df = pd.read_csv(input_file)
        amps, peak_freqs, peak_dbs = _compute_peaks(df)
        style = get_model_style(model_name)

        amp_norm = amps / (2.0 * VT)
        invalid = np.isnan(peak_freqs)

        # Plot only amplitudes where a distinct peak was detected
        valid = ~np.isnan(peak_freqs)
        ax_pf.plot(
            amp_norm[valid],
            peak_freqs[valid],
            color=style["color"],
            linewidth=style["linewidth"],
            linestyle=style["linestyle"],
            label=style["label"],
        )
        ax_pd.plot(
            amp_norm[valid],
            peak_dbs[valid],
            color=style["color"],
            linewidth=style["linewidth"],
            linestyle=style["linestyle"],
            label=style["label"],
        )
        if np.any(invalid):
            ax_pf.scatter(
                amp_norm[invalid],
                np.full(np.sum(invalid), 40.0),
                color=style["color"],
                marker="x",
                s=20,
            )
            ax_pd.scatter(
                amp_norm[invalid],
                np.full(np.sum(invalid), -2.0),
                color=style["color"],
                marker="x",
                s=20,
            )

    x_ticks = [0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0]
    x_formatter = mpl.ticker.FuncFormatter(lambda x, _: f"{x:g}")

    ax_pf.set_ylabel("Resonance Peak (Hz)")
    ax_pf.set_xscale("log")
    ax_pf.set_xlim(0.02, 2.0)
    ax_pf.set_xticks(x_ticks)
    ax_pf.xaxis.set_major_formatter(x_formatter)
    ax_pf.legend(loc="lower left", fontsize=8)
    ax_pf.grid(True, which="both")

    ax_pd.set_ylabel("Resonance Peak (dB)")
    ax_pd.set_xlabel(r"Input Amplitude / $2V_T$")
    ax_pd.set_xscale("log")
    ax_pd.set_xlim(0.02, 2.0)
    ax_pd.set_xticks(x_ticks)
    ax_pd.xaxis.set_major_formatter(x_formatter)
    ax_pd.grid(True, which="both")

    caption = (
        "Fig. 5. Input-level-dependent shift of resonance frequency and "
        "magnitude. Measured under steady-state sinusoidal excitation at "
        "cutoff 1 kHz, resonance k = 2.0, and sampling rate 48 kHz; the "
        r"input-amplitude axis is normalized by $2V_T$ = 52 mV."
    )

    plt.figtext(
        0.08,
        0.02,
        caption,
        wrap=True,
        horizontalalignment="left",
        fontsize=9,
        linespacing=1.4,
    )

    plt.subplots_adjust(bottom=0.22, hspace=0.35)
    fig.savefig(output_file, dpi=200, bbox_inches="tight")
    print(f"wrote: {output_file}")

    if args.show:
        plt.show()
    else:
        plt.close(fig)
