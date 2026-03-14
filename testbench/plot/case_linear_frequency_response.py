# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Plot the linear frequency response using ESS deconvolution or impulse FFT.

H(f) = Y(f)·conj(X(f)) / (|X(f)|² + ε), where X = FFT of ESS input and
Y = FFT of filter output.  For impulse inputs the direct FFT is used instead.
The magnitude |H(f)| is plotted in dB with 1/6-octave smoothing.
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from testbench.plot import apply_plot_style, get_model_style


apply_plot_style()


def add_arguments(parser):
    parser.add_argument(
        "--input",
        type=Path,
        nargs="+",
        default=None,
        help="ESS CSV file(s)",
    )
    parser.add_argument(
        "--model-name",
        nargs="+",
        default=None,
        help="model name(s)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="output image path",
    )
    parser.add_argument(
        "--y-min",
        type=float,
        default=-30.0,
        help="y-axis minimum in dB",
    )
    parser.add_argument(
        "--y-max",
        type=float,
        default=10.0,
        help="y-axis maximum in dB",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="show interactive window",
    )


def default_input_paths(build_dir):
    return [build_dir / "results" / "linear_frequency_response" / "teensy_audio.csv"]


def default_model_names():
    return ["teensy_audio"]


def default_output_path(build_dir):
    return build_dir / "results" / "linear_frequency_response" / "Figure_1.png"


def _n_fft(n_signal):
    """Next power of 2 >= 2*n_signal, at least 2^18."""
    return max(1 << (2 * n_signal - 1).bit_length(), 1 << 18)


def _fractional_octave_smooth(freqs, magnitude_linear, fraction=6, n_points=4000):
    """Apply 1/fraction-octave smoothing via log-frequency resampling + moving average.

    Resamples the spectrum onto a log-spaced grid, then convolves with a
    rectangular window whose width equals 1/fraction octave.  Standard
    fraction values: 3 (1/3-oct), 6 (1/6-oct), 12 (1/12-oct).

    Returns (log_freqs, smoothed_magnitude_linear).
    """
    valid = freqs > 0
    f = freqs[valid]
    m = magnitude_linear[valid]

    f_log = np.exp2(np.linspace(np.log2(f[0]), np.log2(f[-1]), n_points))
    m_log = np.interp(f_log, f, m)

    octaves_total = np.log2(f[-1] / f[0])
    window_pts = max(1, int(round(n_points / octaves_total / fraction)))

    kernel = np.ones(window_pts) / window_pts
    m_smoothed = np.convolve(m_log, kernel, mode="same")

    return f_log, m_smoothed


def compute_frequency_response_ess(input_v, output_v, sampling_rate, smooth_fraction=6):
    """Deconvolve ESS output: H(f) = Y·conj(X) / (|X|² + ε), then 1/6-oct smooth."""
    n_fft = _n_fft(len(input_v))
    X = np.fft.rfft(input_v, n=n_fft)
    Y = np.fft.rfft(output_v, n=n_fft)
    eps = 1e-6 * np.max(np.abs(X) ** 2)
    H = Y * np.conj(X) / (np.abs(X) ** 2 + eps)
    magnitude = np.abs(H)
    freqs = np.fft.rfftfreq(n_fft, 1.0 / sampling_rate)

    f_smooth, m_smooth = _fractional_octave_smooth(freqs, magnitude, fraction=smooth_fraction)
    magnitude_db = 20.0 * np.log10(m_smooth + 1e-10)
    return f_smooth, magnitude_db


def compute_frequency_response_impulse(input_v, output_v, sampling_rate):
    """Direct FFT of impulse response; normalised to input amplitude."""
    input_amp = float(np.max(np.abs(input_v)))
    n_fft = _n_fft(len(output_v))
    Y = np.fft.rfft(output_v, n=n_fft)
    magnitude_db = 20.0 * np.log10(np.abs(Y) + 1e-10) - 20.0 * np.log10(input_amp)
    freqs = np.fft.rfftfreq(n_fft, 1.0 / sampling_rate)
    return freqs, magnitude_db


def compute_frequency_response(input_v, output_v, sampling_rate):
    """Auto-detect ESS vs impulse and compute |H(f)| in dB."""
    if np.count_nonzero(input_v) > 10:
        return compute_frequency_response_ess(input_v, output_v, sampling_rate)
    return compute_frequency_response_impulse(input_v, output_v, sampling_rate)


def compute_metrics(dfs):
    """Return per-model magnitude deviation vs SPICE (dB).

    Reports bias (mean error = systematic gain offset) and std (error
    standard deviation = shape deviation), which together decompose RMSE:
      RMSE² = bias² + std²
    A large bias with small std indicates a uniform gain offset (e.g. JUCE).
    A small bias with large std indicates frequency-dependent shape errors.

    Comparison is restricted to frequencies where the SPICE response is
    within 40 dB of its peak (passband + transition band), excluding the
    deep stopband where inter-model differences are meaningless.
    Returns {} when SPICE is absent.
    """
    if "spice" not in dfs:
        return {}
    f_grid = np.logspace(np.log10(20.0), np.log10(20000.0), 500)
    spice_df = dfs["spice"]
    spice_curves = {}
    for cutoff_hz in sorted(spice_df["cutoff_hz"].unique()):
        g = spice_df[spice_df["cutoff_hz"] == cutoff_hz].sort_values("time_s")
        sr = float(g["sampling_rate"].iloc[0])
        f, db = compute_frequency_response(g["input_v"].to_numpy(), g["output_v"].to_numpy(), sr)
        spice_curves[cutoff_hz] = np.interp(f_grid, f, db)

    results = {}
    for model_name, df in dfs.items():
        if model_name == "spice":
            continue
        errors = []
        for cutoff_hz, db_spice in spice_curves.items():
            g = df[df["cutoff_hz"] == cutoff_hz].sort_values("time_s")
            if g.empty:
                continue
            sr = float(g["sampling_rate"].iloc[0])
            f, db = compute_frequency_response(g["input_v"].to_numpy(), g["output_v"].to_numpy(), sr)
            db_model = np.interp(f_grid, f, db)
            # Compare only where SPICE response is within 40 dB of its peak
            # (passband + transition band); excludes deep stopband noise.
            valid = db_spice >= (np.max(db_spice) - 40.0)
            errors.append((db_model - db_spice)[valid])
        if errors:
            err = np.concatenate(errors)
            bias = float(np.mean(err))
            std  = float(np.std(err))
            results[model_name] = {
                "bias (dB)": bias,
                "std (dB)":  std,
            }
    return results


def plot_one_model(ax, df, model_name):
    style = get_model_style(model_name)
    cutoff_values = sorted(df["cutoff_hz"].unique())

    first = True
    for cutoff_hz in cutoff_values:
        group = df[df["cutoff_hz"] == cutoff_hz].sort_values("time_s")

        sampling_rate = float(group["sampling_rate"].iloc[0])
        input_v  = group["input_v"].to_numpy()
        output_v = group["output_v"].to_numpy()

        freqs, magnitude_db = compute_frequency_response(
            input_v, output_v, sampling_rate
        )

        label = style["label"] if first else None
        first = False

        ax.semilogx(
            freqs,
            magnitude_db,
            color=style["color"],
            linewidth=style["linewidth"],
            linestyle=style["linestyle"],
            label=label,
        )


def run(args, root_dir, build_dir):
    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model_name if args.model_name is not None else default_model_names()

    if len(input_files) != len(model_names):
        raise ValueError("--input and --model-name must have the same number of entries")

    output_file = args.output if args.output is not None else default_output_path(build_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(10, 5), dpi=200)

    dfs = {}
    for input_file, model_name in zip(input_files, model_names):
        dfs[model_name] = pd.read_csv(input_file)

    for model_name, df in dfs.items():
        plot_one_model(ax, df, model_name)

    xticks = [30, 100, 300, 1000, 3000, 10000]
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(x) for x in xticks])

    ax.set_xlim(10, 14000)
    ax.set_ylim(args.y_min, args.y_max)
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Magnitude (dB)")
    ax.grid(True, which="both")
    ax.legend()

    caption = (
        "Fig. 1. Linear frequency response over the 88-key grand-piano "
        "range. Measured with a logarithmic sine-sweep input at resonance "
        "k = 2.0, input amplitude 0.01 V, and sampling rate 48 kHz."
    )

    plt.figtext(
        0.1,
        0.02,
        caption,
        wrap=True,
        horizontalalignment="left",
        fontsize=10,
        linespacing=1.5,
    )

    plt.subplots_adjust(bottom=0.22)
    fig.savefig(output_file, dpi=200)
    print(f"wrote: {output_file}")

    from testbench.plot import print_metrics
    print_metrics("linear_frequency_response", "magnitude deviation vs SPICE (20 Hz–20 kHz)",
                  compute_metrics(dfs))

    if args.show:
        plt.show()
    else:
        plt.close(fig)
