"""Plot measured cut-off frequency versus the natural cut-off frequency parameter.

The cut-off is taken as the upper −3 dB crossing relative to the resonance
peak of the impulse response.
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from testbench.plot import (
    DB_3,
    add_figure_label_argument,
    apply_plot_style,
    compose_caption,
    draw_single_panel_caption,
    format_model_labels,
    get_ordered_model_styles,
)


apply_plot_style()


def add_arguments(parser):
    add_figure_label_argument(parser)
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
    return [build_dir / "results" / "linear_cutoff_accuracy" / "spice.csv"]


def default_model_names():
    return ["spice"]


def default_output_path(build_dir):
    return build_dir / "results" / "linear_cutoff_accuracy" / "Figure_2.png"


def impulse_to_transfer_function(output_v, sampling_rate):
    n = len(output_v)
    nfft = 8 * n
    spectrum = np.fft.rfft(output_v, n=nfft)
    mag = np.abs(spectrum)
    if np.max(mag) <= 0:
        return None, None
    mag_db = 20.0 * np.log10(mag + 1e-15)
    freqs = np.fft.rfftfreq(nfft, 1.0 / sampling_rate)
    return freqs, mag_db


def measure_cutoff_frequency(freqs, mag_db):
    """Return the upper half-power crossing frequency (−3 dB from the resonance peak).

    Searches upward from the peak index and interpolates linearly between the
    two bracketing samples.  Returns NaN if no crossing is found.
    """
    peak_idx = int(np.argmax(mag_db))
    peak_db = mag_db[peak_idx]
    target_db = peak_db - DB_3

    for i in range(peak_idx, len(freqs) - 1):
        if mag_db[i] >= target_db and mag_db[i + 1] <= target_db:
            f1, f2 = freqs[i], freqs[i + 1]
            m1, m2 = mag_db[i], mag_db[i + 1]
            if m1 == m2:
                return float(f1)
            t = (target_db - m1) / (m2 - m1)
            return float(f1 + t * (f2 - f1))

    return np.nan


def compute_peak_data(df):
    cutoff_values = sorted(df["cutoff_hz"].unique())
    nominal_fcs = []
    measured_cutoffs = []
    for cutoff_hz in cutoff_values:
        group = df[df["cutoff_hz"] == cutoff_hz].sort_values("time_s")
        sampling_rate = float(group["sampling_rate"].iloc[0])
        output_v = group["output_v"].to_numpy()
        freqs, mag_db = impulse_to_transfer_function(output_v, sampling_rate)
        if freqs is None:
            continue
        measured_cutoff = measure_cutoff_frequency(freqs, mag_db)
        if np.isnan(measured_cutoff):
            continue
        measured_cutoffs.append(measured_cutoff)
        nominal_fcs.append(cutoff_hz)
    return np.array(nominal_fcs), np.array(measured_cutoffs)


def compute_metrics(dfs):
    """Return per-model RMSE and max error of measured cut-off vs SPICE (cents).

    Error is expressed in cents (1200 * log2(model / spice)) so that accuracy
    is weighted uniformly across the cutoff frequency range.
    dfs maps model_name -> DataFrame.  Returns {} when SPICE is absent or has
    no valid measurements.
    """
    if "spice" not in dfs:
        return {}
    spice_fcs, spice_measured = compute_peak_data(dfs["spice"])
    if len(spice_fcs) == 0:
        return {}
    results = {}
    for model_name, df in dfs.items():
        if model_name == "spice":
            continue
        model_fcs, model_measured = compute_peak_data(df)
        if len(model_fcs) == 0:
            continue
        # Compare only at cutoff values present in both datasets.
        common = np.intersect1d(np.round(spice_fcs).astype(int),
                                np.round(model_fcs).astype(int))
        if len(common) == 0:
            continue
        s_vals = spice_measured[np.isin(np.round(spice_fcs).astype(int), common)]
        m_vals = model_measured[np.isin(np.round(model_fcs).astype(int), common)]
        diff_cents = 1200.0 * np.log2(m_vals / s_vals)
        results[model_name] = {
            "RMSE (cents)": float(np.sqrt(np.mean(diff_cents ** 2))),
            "max |err| (cents)": float(np.max(np.abs(diff_cents))),
        }
    return results


def _linear_ticks_in_range(lower, upper, step=1000):
    start = int(np.ceil(lower / step) * step)
    ticks = list(range(start, int(upper) + 1, step))
    if lower <= 0 <= upper and 0 not in ticks:
        ticks = [0] + ticks
    return ticks if len(ticks) >= 2 else [lower, upper]


def run(args, root_dir, build_dir):
    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model if args.model is not None else default_model_names()

    if len(input_files) != len(model_names):
        raise ValueError("--input and --models must have the same number of entries")

    output_file = args.output if args.output is not None else default_output_path(build_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(8, 5), dpi=200)
    ax.set_aspect("equal")
    x_values = []
    y_values = []

    dfs = {}
    for input_file, model_name in zip(input_files, model_names):
        dfs[model_name] = pd.read_csv(input_file)

    ordered_styles = get_ordered_model_styles(model_names)

    for model_name in model_names:
        df = dfs[model_name]
        nominal_fcs, peak_freqs = compute_peak_data(df)
        x_values.append(nominal_fcs)
        y_values.append(peak_freqs)

        style = ordered_styles[model_name]
        ax.plot(
            nominal_fcs,
            peak_freqs,
            color=style["color"],
            linewidth=style["linewidth"],
            linestyle=style["linestyle"],
            label=style["label"],
        )

    x_all = np.concatenate(x_values)
    axis_min = min(float(np.min(x_all)), 20.0)
    axis_max = 4000.0
    y_all = np.concatenate(y_values)
    y_min = min(float(np.min(y_all)), axis_min)
    y_max = min(float(np.max(y_all) * 1.05), axis_max)

    xticks = _linear_ticks_in_range(0.0, axis_max)
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(x) for x in xticks])
    yticks = _linear_ticks_in_range(0.0, axis_max)
    ax.set_yticks(yticks)
    ax.set_yticklabels([str(x) for x in yticks])

    ax.set_xlim(0.0, axis_max)
    ax.set_ylim(0.0, axis_max)
    ax.set_xlabel("Natural Cut-off Frequency Parameter (Hz)")
    ax.set_ylabel("Measured Cut-off Frequency (Hz)")
    ax.grid(True, which="both")
    ax.legend()

    first_df = next(iter(dfs.values()))
    caption = "" if args.no_caption else compose_caption(
        args.figure_label,
        "Fig. 2.",
        "Cut-off tuning accuracy relative to the reference ladder filter "
        "circuit simulated in SPICE, "
        f"comparing {format_model_labels(model_names)}. This plot shows how "
        "accurately the realised cut-off follows the natural cut-off "
        "parameter, with the measured cut-off taken as the upper half-power "
        f"crossing relative to the resonance peak at resonance k = "
        f"{float(first_df['resonance_k'].iloc[0]):.4g} and sampling rate "
        f"{float(first_df['sampling_rate'].iloc[0])/1000:.0f} kHz."
    )

    draw_single_panel_caption(fig, caption)
    fig.savefig(output_file, dpi=200)
    print(f'wrote: {output_file}')

    from testbench.plot import print_metrics
    print_metrics("linear_cutoff_accuracy", "measured cut-off deviation vs SPICE (cents)",
                  compute_metrics(dfs))

    if args.show:
        plt.show()
    else:
        plt.close(fig)
