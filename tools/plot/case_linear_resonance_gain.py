from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from tools.plot import get_model_style


DB_3 = 3.010299956639812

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
    return [build_dir / "results" / "linear_resonance_gain" / "spice.csv"]


def default_model_names():
    return ["spice"]


def default_output_path(build_dir):
    return build_dir / "results" / "linear_resonance_gain" / "Figure_3.png"


def impulse_to_mag_db(output_v, sampling_rate):
    n = len(output_v)
    nfft = 8 * n
    spectrum = np.fft.rfft(output_v, n=nfft)
    mag = np.abs(spectrum)
    dc = mag[0]
    if dc <= 0:
        return None, None
    mag_db = 20.0 * np.log10(np.maximum(mag / dc, 1e-15))
    freqs = np.fft.rfftfreq(nfft, 1.0 / sampling_rate)
    return freqs, mag_db


def measure_q_factor(freqs, mag_db):
    peak_idx = int(np.argmax(mag_db))
    peak_freq = freqs[peak_idx]
    peak_db = mag_db[peak_idx]

    if peak_db < 0.5:  # peak too shallow to measure
        return np.nan

    target_db = peak_db - DB_3

    f_upper = np.nan
    for i in range(peak_idx, len(freqs) - 1):
        if mag_db[i] >= target_db and mag_db[i + 1] <= target_db:
            t = (target_db - mag_db[i]) / (mag_db[i + 1] - mag_db[i])
            f_upper = freqs[i] + t * (freqs[i + 1] - freqs[i])
            break

    f_lower = np.nan
    lower_limit = peak_freq / 10.0
    for i in range(peak_idx, 0, -1):
        if freqs[i] < lower_limit:
            break
        if mag_db[i] >= target_db and mag_db[i - 1] <= target_db:
            t = (target_db - mag_db[i]) / (mag_db[i - 1] - mag_db[i])
            f_lower = freqs[i] + t * (freqs[i - 1] - freqs[i])
            break

    if np.isnan(f_upper) or np.isnan(f_lower) or (f_upper - f_lower) <= 0:
        return np.nan

    return float(peak_freq / (f_upper - f_lower))


def compute_q_data(df):
    cutoff_values = sorted(df["cutoff_hz"].unique())
    nominal_fcs = []
    q_values = []
    for cutoff_hz in cutoff_values:
        group = df[df["cutoff_hz"] == cutoff_hz].sort_values("time_s")
        sampling_rate = float(group["sampling_rate"].iloc[0])
        output_v = group["output_v"].to_numpy()
        freqs, mag_db = impulse_to_mag_db(output_v, sampling_rate)
        if freqs is None:
            continue
        q = measure_q_factor(freqs, mag_db)
        if np.isnan(q) or q <= 1:
            continue
        nominal_fcs.append(cutoff_hz)
        q_values.append(q)
    return np.array(nominal_fcs), np.array(q_values)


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

    fig, ax = plt.subplots(figsize=(8, 5), dpi=200)
    x_values = []
    y_values = []

    for input_file, model_name in zip(input_files, model_names):
        df = pd.read_csv(input_file)
        nominal_fcs, q_values = compute_q_data(df)
        if len(nominal_fcs) == 0:
            continue
        x_values.append(nominal_fcs)
        y_values.append(q_values)
        style = get_model_style(model_name)
        ax.plot(
            nominal_fcs,
            q_values,
            color=style["color"],
            linewidth=style["linewidth"],
            linestyle=style["linestyle"],
            label=style["label"],
        )

    x_all = np.concatenate(x_values)
    x_min = 0.0
    x_max = 4000.0

    xticks = _linear_ticks_in_range(x_min, x_max)
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(x) for x in xticks])

    ax.set_xlim(x_min, x_max)
    ax.set_ylim(0, 5)
    ax.set_xlabel("Natural Cut-off Frequency Parameter (Hz)")
    ax.set_ylabel("Measured Q Factor")
    ax.grid(True)
    ax.legend(loc="upper left")

    caption = (
        "Fig. 3. Measured Q factor versus natural cut-off frequency "
        "parameter. The measured Q factor is estimated as Q = fc / delta f, "
        "where fc is the measured cut-off frequency and delta f is the "
        "half-power bandwidth, with resonance k = 2.0 and sampling rate "
        "48 kHz."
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
