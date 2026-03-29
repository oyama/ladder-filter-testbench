"""Plot the output waveform around the moment the input stops.

Compares whether models sustain self-oscillation after strong excitation is
removed.  Each model gets its own subplot, all sharing the same time axis.
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from testbench.plot import (
    add_figure_label_argument,
    apply_plot_style,
    compose_caption,
    draw_multi_panel_caption,
    format_model_labels,
    get_model_style,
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
        help="model name(s), e.g. spice dangelo2014 zavalishin2012",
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
    return [build_dir / "results" / "self_oscillation_sustain" / "spice.csv"]


def default_model_names():
    return ["spice"]


def default_output_path(build_dir):
    return build_dir / "results" / "self_oscillation_sustain" / "Figure_4.png"


def find_divergence_time(df):
    """Return the first time at which output_v is non-finite, or None."""
    mask = ~np.isfinite(df["output_v"])
    if mask.any():
        return float(df.loc[mask, "time_s"].iloc[0])
    return None


def find_input_stop_time(df):
    """Return the last time at which |input_v| > 1% of its peak."""
    peak = df["input_v"].abs().max()
    if peak == 0:
        return float(df["time_s"].max()) / 2.0
    active = df.loc[df["input_v"].abs() > peak * 0.01, "time_s"]
    return float(active.max()) if not active.empty else float(df["time_s"].max()) / 2.0


def estimate_input_frequency_hz(df):
    """Estimate the gated sine frequency from the active input segment."""
    input_v = df["input_v"].to_numpy(dtype=np.float64)
    if len(input_v) < 8:
        return None

    peak = float(np.max(np.abs(input_v)))
    if peak <= 0:
        return None

    active = np.abs(input_v) > peak * 0.1
    if np.count_nonzero(active) < 16:
        return None

    segment = input_v[active]
    fs = float(df["sampling_rate"].iloc[0])
    spectrum = np.fft.rfft(segment * np.hanning(len(segment)))
    freqs = np.fft.rfftfreq(len(segment), 1.0 / fs)
    if len(freqs) < 2:
        return None

    peak_idx = 1 + int(np.argmax(np.abs(spectrum[1:])))
    return float(freqs[peak_idx])


def compute_metrics(dfs):
    """Return per-model self-oscillation RMS amplitude (mV) in the final 0.5 s.

    All models are included (no SPICE reference comparison); a value well above
    zero indicates that self-oscillation is sustained after the input stops.
    """
    results = {}
    for model_name, df in dfs.items():
        t_end = float(df["time_s"].max())
        mask = df["time_s"] > t_end - 0.5
        tail = df.loc[mask, "output_v"].to_numpy(dtype=np.float64)
        rms_mv = float(np.sqrt(np.mean(tail ** 2))) * 1000.0
        results[model_name] = {"self-osc RMS (mV)": rms_mv}
    return results


def run(args, root_dir, build_dir):
    input_files = args.input if args.input is not None else default_input_paths(build_dir)
    model_names = args.model if args.model is not None else default_model_names()

    if len(input_files) != len(model_names):
        raise ValueError("--input and --models must have the same number of entries")

    output_file = args.output if args.output is not None else default_output_path(build_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    n = len(model_names)
    ncols = 2
    nrows = int(np.ceil(n / ncols))
    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=(12.5, 2.0 * nrows),
        sharex=True,
        dpi=200,
    )
    axes = np.atleast_1d(axes).ravel()

    t_stop = None

    dfs = {}
    for input_file, model_name in zip(input_files, model_names):
        dfs[model_name] = pd.read_csv(input_file)

    for ax, model_name in zip(axes, model_names):
        df = dfs[model_name]
        style = get_model_style(model_name)
        ax.set_title(style["label"])
        style["color"] = "black"
        style["linewidth"] = 0.5
        style["linestyle"] = "-"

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
        ax.axvline(x=t_stop, color="gray", linewidth=0.5, linestyle="--")
        ax.set_ylim(-0.02, 0.02)

        t_div = find_divergence_time(df)
        if t_div is not None:
            ax.text(
                0.5, 0.5,
                f"diverged at {t_div:.3f} s",
                transform=ax.transAxes,
                ha="center", va="center",
                fontsize=10, color="black",
                bbox={"facecolor": "white", "edgecolor": "black",
                      "alpha": 0.85, "pad": 3},
            )

        ax.grid(True)

    for ax in axes[n:]:
        ax.remove()

    fig.supylabel("Output Voltage (V)")
    for ax in axes[max(0, n - ncols):n]:
        ax.set_xlabel("Time (s)")

    first_df = next(iter(dfs.values()))
    input_freq_hz = estimate_input_frequency_hz(first_df)
    caption = "" if args.no_caption else compose_caption(
        args.figure_label,
        "Fig. 4.",
        "Self-oscillation sustain relative to the reference ladder filter "
        "circuit simulated in SPICE, "
        f"comparing {format_model_labels(model_names)}. A strong sine input "
        f"of {float(first_df['input_amp'].iloc[0]):.4g} V"
        f"{'' if input_freq_hz is None else f' at {input_freq_hz:.1f} Hz'} "
        f"is applied for 1 s at cutoff {float(first_df['cutoff_hz'].iloc[0]):.0f} Hz, "
        f"resonance k = {float(first_df['resonance_k'].iloc[0]):.4g}, and "
        f"sampling rate {float(first_df['sampling_rate'].iloc[0])/1000:.0f} kHz, then "
        "removed to reveal whether self-oscillation is sustained."
    )

    fig.subplots_adjust(bottom=0.18, hspace=0.18, wspace=0.16)
    draw_multi_panel_caption(fig, caption, width=132)
    fig.savefig(output_file, dpi=200, bbox_inches="tight")
    print(f'wrote: {output_file}')

    from testbench.plot import print_metrics
    print_metrics("self_oscillation_sustain", "self-oscillation RMS amplitude (final 0.5 s)",
                  compute_metrics(dfs))

    if args.show:
        plt.show()
    else:
        plt.close(fig)
