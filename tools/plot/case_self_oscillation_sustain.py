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
        "--window-s",
        type=float,
        default=0.05,
        help="half-width of time window around input stop (s)",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="show interactive window",
    )


def default_input_paths(build_dir):
    return [build_dir / "results" / "self_oscillation" / "spice.csv"]


def default_model_names():
    return ["spice"]


def default_output_path(build_dir):
    return build_dir / "results" / "self_oscillation" / "Figure_4.png"


def find_input_stop_time(df):
    """Return the last time at which |input_v| > 1% of its peak."""
    peak = df["input_v"].abs().max()
    if peak == 0:
        return float(df["time_s"].max()) / 2.0
    active = df.loc[df["input_v"].abs() > peak * 0.01, "time_s"]
    return float(active.max()) if not active.empty else float(df["time_s"].max()) / 2.0


def run(args, root_dir, build_dir):
    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model_name if args.model_name is not None else default_model_names()

    if len(input_files) != len(model_names):
        raise ValueError("--input and --model-name must have the same number of entries")

    output_file = args.output if args.output is not None else default_output_path(build_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    n = len(model_names)
    fig, axes = plt.subplots(n, 1, figsize=(10, 2.2 * n), sharex=True, dpi=200)
    if n == 1:
        axes = [axes]

    t_stop = None

    for ax, input_file, model_name in zip(axes, input_files, model_names):
        df = pd.read_csv(input_file)
        style = get_model_style(model_name)

        if t_stop is None:
            t_stop = find_input_stop_time(df)

        window = args.window_s
        mask = (df["time_s"] >= t_stop - window) & (df["time_s"] <= t_stop + window)
        segment = df.loc[mask]

        ax.plot(
            segment["time_s"],
            segment["output_v"],
            color=style["color"],
            linewidth=style["linewidth"],
            linestyle=style["linestyle"],
        )
        ax.axvline(x=t_stop, color="gray", linewidth=0.8, linestyle="--")

        y_max = segment["output_v"].abs().max()
        if y_max > 0:
            ax.set_ylim(-y_max * 1.2, y_max * 1.2)

        ax.text(
            0.01,
            0.92,
            style["label"],
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=10,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.8, "pad": 1.5},
        )
        ax.grid(True)

    fig.supylabel("Output Voltage (V)")
    axes[-1].set_xlabel("Time (s)")

    # Shared x-axis label at the top of the figure
    plt.setp(axes[:-1], xlabel="")

    caption = (
        "Fig. 4. Self-oscillation sustain after strong excitation. Measured "
        "with a 1-s, 1570.8-Hz sine input at cutoff 1 kHz, resonance "
        "k = 4.3, and sampling rate 48 kHz, followed by a 1-s observation "
        "interval."
    )

    plt.figtext(
        0.1,
        0.03,
        caption,
        wrap=True,
        horizontalalignment="left",
        fontsize=10,
        linespacing=1.5,
    )

    plt.subplots_adjust(bottom=0.12, hspace=0.08)
    fig.savefig(output_file, dpi=200, bbox_inches="tight")
    print(f'wrote: {output_file}')

    if args.show:
        plt.show()
    else:
        plt.close(fig)
