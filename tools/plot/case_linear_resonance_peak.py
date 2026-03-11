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


def add_arguments(parser):
    parser.add_argument(
        "--input",
        type=Path,
        nargs="+",
        default=None,
        help="normalized CSV file(s)",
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
    return [build_dir / "results" / "linear_resonance_peak" / "spice.csv"]


def default_model_names():
    return ["spice"]


def default_output_path(build_dir):
    return build_dir / "results" / "linear_resonance_peak" / "Figure_2.png"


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
    peak_idx = int(np.argmax(mag_db))
    peak_db = mag_db[peak_idx]
    target_db = peak_db - 3.010299956639812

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


def _linear_ticks_in_range(lower, upper, step=1000):
    start = int(np.ceil(lower / step) * step)
    ticks = list(range(start, int(upper) + 1, step))
    if lower <= 0 <= upper and 0 not in ticks:
        ticks = [0] + ticks
    return ticks if len(ticks) >= 2 else [lower, upper]


def run(args, root_dir, build_dir):
    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model_name if args.model_name is not None else default_model_names()

    if len(input_files) != len(model_names):
        raise ValueError("--input and --model-name must have the same number of entries")

    output_file = args.output if args.output is not None else default_output_path(build_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(6, 6), dpi=200)
    ax.set_aspect("equal")
    x_values = []
    y_values = []

    for input_file, model_name in zip(input_files, model_names):
        df = pd.read_csv(input_file)
        nominal_fcs, peak_freqs = compute_peak_data(df)
        x_values.append(nominal_fcs)
        y_values.append(peak_freqs)

        style = get_model_style(model_name)
        if model_name == "spice":
            ax.plot(
                nominal_fcs,
                peak_freqs,
                color=style["color"],
                linewidth=style["linewidth"],
                linestyle=style["linestyle"],
                label=style["label"],
            )
        else:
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

    caption = (
        "Fig. 2. Measured cut-off frequency versus natural cut-off "
        "frequency parameter. The measured cut-off frequency is taken as "
        "the upper half-power crossing relative to the resonance peak, "
        "with resonance k = 2.0 and sampling rate 48 kHz."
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
    print(f'wrote: {output_file}')

    if args.show:
        plt.show()
    else:
        plt.close(fig)
