# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Plot the input-level-dependent resonance peak frequency and magnitude.

Measures nonlinear cutoff shift by sweeping sine frequency around the
resonance peak for each input amplitude and fitting a parabola in
log-frequency space to locate the peak.
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from testbench.plot import (
    apply_plot_style,
    default_case_input_paths,
    default_case_output_path,
    get_model_style,
    paper_layout,
)


REPORT_DESCRIPTION = "Resonance peak frequency deviation vs SPICE (cents)"

_CASE_NAME = "nonlinear_cutoff_shift"
_FIGURE_NUM = 5


def add_arguments(parser):
    parser.add_argument(
        "--input",
        type=Path,
        nargs="+",
        default=None,
        help="CSV file(s) with columns freq_hz, input_amp, gain_db",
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

    return 10.0**lf_peak, float(np.polyval(coeffs, lf_peak))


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


def compute_metrics(dfs, reference_model="spice"):
    """Return per-model RMSE and max error of resonance peak frequency vs reference (cents).

    Error is expressed in cents (1200 * log2(model / spice)) for uniform
    weighting across the frequency range.  Only amplitude points where both
    the reference and the model produce a valid peak (non-NaN) contribute.
    Returns {} when the reference is absent or has no valid peaks.
    """
    if reference_model not in dfs:
        return {}
    ref_amps, ref_pf, ref_pd = _compute_peaks(dfs[reference_model])
    ref_valid = ~np.isnan(ref_pf)
    if not np.any(ref_valid):
        return {}
    results = {}
    for model_name, df in dfs.items():
        if model_name == reference_model:
            continue
        model_amps, model_pf, model_pd = _compute_peaks(df)
        both_valid = ref_valid & ~np.isnan(model_pf)
        if not np.any(both_valid):
            continue
        diff_cents = 1200.0 * np.log2(model_pf[both_valid] / ref_pf[both_valid])
        diff_gain_db = model_pd[both_valid] - ref_pd[both_valid]
        results[model_name] = {
            "RMSE (cents)": float(np.sqrt(np.mean(diff_cents**2))),
            "max |err| (cents)": float(np.max(np.abs(diff_cents))),
            "Gain RMSE (dB)": float(np.sqrt(np.mean(diff_gain_db**2))),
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

    fig, (ax_pf, ax_pd) = plt.subplots(2, 1, figsize=(3.5, 2.4), dpi=400)

    dfs = {}
    for input_file, model_name in zip(input_files, model_names):
        dfs[model_name] = pd.read_csv(input_file)

    for model_name in model_names:
        df = dfs[model_name]
        amps, peak_freqs, peak_dbs = _compute_peaks(df)
        style = get_model_style(model_name)

        amp_plot = amps
        invalid = np.isnan(peak_freqs)

        # Plot only amplitudes where a distinct peak was detected
        valid = ~np.isnan(peak_freqs)
        ax_pf.plot(
            amp_plot[valid],
            peak_freqs[valid],
            color=style["color"],
            linewidth=style["linewidth"],
            linestyle=style["linestyle"],
            label=style["label"],
        )
        ax_pd.plot(
            amp_plot[valid],
            peak_dbs[valid],
            color=style["color"],
            linewidth=style["linewidth"],
            linestyle=style["linestyle"],
            label=style["label"],
        )
        if np.any(invalid):
            ax_pf.scatter(
                amp_plot[invalid],
                np.full(np.sum(invalid), 40.0),
                color=style["color"],
                marker="x",
                s=20,
            )
            ax_pd.scatter(
                amp_plot[invalid],
                np.full(np.sum(invalid), -2.0),
                color=style["color"],
                marker="x",
                s=20,
            )

    x_ticks = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1]
    x_formatter = mpl.ticker.FuncFormatter(lambda x, _: f"{x:g}")

    ax_pf.set_ylabel("Peak Freq. (Hz)", labelpad=2)
    ax_pf.set_xscale("log")
    ax_pf.set_xlim(0.001, 0.104)
    ax_pf.set_xticks(x_ticks)
    ax_pf.xaxis.set_major_formatter(x_formatter)
    ax_pf.tick_params(labelbottom=True)
    ax_pf.legend(loc="lower left", ncol=2)
    ax_pf.grid(True, which="both")

    ax_pd.set_ylabel("Peak Gain (dB)", labelpad=2)
    ax_pd.set_xlabel("Input Amplitude (V)")
    ax_pd.set_xscale("log")
    ax_pd.set_xlim(0.001, 0.104)
    ax_pd.set_xticks(x_ticks)
    ax_pd.xaxis.set_major_formatter(x_formatter)
    ax_pd.grid(True, which="both")

    fig.align_ylabels([ax_pf, ax_pd])
    paper_layout(fig, h_pad=0.5)
    fig.savefig(output_file, dpi=400)
    print(f"wrote: {output_file}")

    from testbench.plot import print_metrics

    print_metrics(
        "nonlinear_cutoff_shift",
        "resonance peak frequency deviation vs SPICE",
        compute_metrics(dfs),
    )

    if args.show:
        plt.show()
    else:
        plt.close(fig)
