from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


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

DEFAULT_MODEL_STYLES = {
    "spice": {
        "label": "SPICE",
        "color": "black",
        "linewidth": 1.2,
        "linestyle": "solid",
    },
    "dangelo2014": {
        "label": "D'Angelo 2014",
        "color": "gray",
        "linewidth": 0.8,
        "linestyle": "solid",
    },
    "juce": {
        "label": "JUCE",
        "color": "red",
        "linewidth": 0.8,
        "linestyle": "solid",
    },
    "teensy": {
        "label": "Teensy",
        "color": "gray",
        "linewidth": 0.8,
        "linestyle": "dotted",
    },
    "daisy": {
        "label": "Daisy",
        "color": "gray",
        "linewidth": 0.8,
        "linestyle": "dashdot",
    },
    "huovilainen": {
        "label": "Huovilainen",
        "color": "gray",
        "linewidth": 0.8,
        "linestyle": "solid",
    },
}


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
        help="model name(s), e.g. SPICE darsana teensy",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="output image path",
    )
    parser.add_argument(
        "--n-fft",
        type=int,
        default=1036800,
        help="FFT size",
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
    return [build_dir / "out" / "linear_response_shape" / "spice.csv"]


def default_model_names():
    return ["SPICE"]


def default_output_path(build_dir):
    return build_dir / "out" / "linear_response_shape" / "comparison.png"


def get_model_style(model_name):
    key = model_name.lower()
    if key in DEFAULT_MODEL_STYLES:
        return DEFAULT_MODEL_STYLES[key]

    return {
        "label": model_name,
        "color": "gray",
        "linewidth": 0.8,
        "linestyle": "solid",
    }


def compute_magnitude_db(output_signal, n_fft):
    fft_data = np.fft.rfft(output_signal, n=n_fft)
    magnitude_db = 20.0 * np.log10(np.abs(fft_data) + 1.0e-10) - 20.0 * np.log10(0.01)

    return magnitude_db


def plot_one_model(ax, df, model_name, n_fft):
    style = get_model_style(model_name)
    cutoff_values = sorted(df["cutoff_hz"].unique())

    first = True
    for cutoff_hz in cutoff_values:
        group = df[df["cutoff_hz"] == cutoff_hz].sort_values("time_s")

        sampling_rate = float(group["sampling_rate"].iloc[0])
        output_v = group["output_v"].to_numpy()

        magnitude_db = compute_magnitude_db(output_v, n_fft)
        freqs = np.fft.rfftfreq(n_fft, 1.0 / sampling_rate)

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

    for input_file, model_name in zip(input_files, model_names):
        df = pd.read_csv(input_file)
        plot_one_model(ax, df, model_name, args.n_fft)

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
        "Fig. 1. Frequency response of ladder filter implementations compared against a SPICE "
        "simulation reference across the grand piano range. Magnitude responses are shown for "
        "multiple cutoff settings to illustrate tuning behavior and resonance characteristics "
        "across the spectrum."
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

    if args.show:
        plt.show()
    else:
        plt.close(fig)
