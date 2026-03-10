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
    return [build_dir / "out" / "linear_resonance_peak" / "spice.csv"]


def default_model_names():
    return ["spice"]


def default_output_path(build_dir):
    return build_dir / "out" / "linear_resonance_peak" / "Figure_2.png"


def find_peak_frequency(output_v, sampling_rate):
    n = len(output_v)
    spectrum = np.fft.rfft(output_v, n=n)
    freqs = np.fft.rfftfreq(n, 1.0 / sampling_rate)
    mag = np.abs(spectrum)
    # Exclude DC bin (index 0)
    peak_idx = int(np.argmax(mag[1:])) + 1
    return float(freqs[peak_idx])


def compute_peak_data(df):
    cutoff_values = sorted(df["cutoff_hz"].unique())
    nominal_fcs = []
    peak_freqs = []
    for cutoff_hz in cutoff_values:
        group = df[df["cutoff_hz"] == cutoff_hz].sort_values("time_s")
        sampling_rate = float(group["sampling_rate"].iloc[0])
        output_v = group["output_v"].to_numpy()
        peak_freqs.append(find_peak_frequency(output_v, sampling_rate))
        nominal_fcs.append(cutoff_hz)
    return np.array(nominal_fcs), np.array(peak_freqs)


def run(args, root_dir, build_dir):
    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model_name if args.model_name is not None else default_model_names()

    if len(input_files) != len(model_names):
        raise ValueError("--input and --model-name must have the same number of entries")

    output_file = args.output if args.output is not None else default_output_path(build_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(6, 6), dpi=200)
    ax.set_aspect("equal")

    for input_file, model_name in zip(input_files, model_names):
        df = pd.read_csv(input_file)
        nominal_fcs, peak_freqs = compute_peak_data(df)
        style = get_model_style(model_name)
        if model_name == "spice":
            ax.loglog(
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
                marker="o",
                markersize=4,
                linestyle="",
                label=style["label"],
            )

    xticks = [20, 50, 100, 300, 1000, 3000, 10000, 20000]
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(x) for x in xticks])
    yticks = [20, 50, 100, 300, 1000, 3000, 10000, 20000]
    ax.set_yticks(yticks)
    ax.set_yticklabels([str(x) for x in yticks])

    ax.set_xlim(20, 20000)
    ax.set_ylim(20, 20000)
    ax.set_xlabel("Natural Cut-off Frequency (Hz)")
    ax.set_ylabel("Measured Resonance Peak (Hz)")
    ax.grid(True, which="both")
    ax.legend()

    caption = (
        "Fig. 2. Resonance-peak-frequency accuracy relative to the analog "
        "SPICE reference. Measured versus natural cut-off frequency at "
        "resonance k = 2.0. The SPICE reference is sampled from 20 Hz to "
        "20 kHz at 4 steps per octave; digital models are sampled from "
        "50 Hz to 12 kHz at 1 step per octave."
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
