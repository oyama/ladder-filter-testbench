"""Plot measured Q factor versus the natural cut-off frequency parameter.

Q is estimated as Q = fc / Δf, where Δf is the half-power bandwidth of the
resonance peak in the impulse response.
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
    return [build_dir / "results" / "linear_resonance_gain" / "spice.csv"]


def default_model_names():
    return ["spice"]


def default_output_path(build_dir):
    return build_dir / "results" / "linear_resonance_gain" / "Figure_3.png"


def impulse_to_mag_db(output_v, sampling_rate):
    """Compute |H(f)| in dB from an impulse response, normalised to the DC (0 Hz) bin."""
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
    """Estimate Q = fc / Δf from the resonance peak and its half-power bandwidth.

    Searches for both the upper and lower −3 dB crossings by linear
    interpolation.  Returns NaN if the peak is too shallow (< 0.5 dB above
    the −3 dB target) or if either crossing cannot be found.
    """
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


def compute_metrics(dfs):
    """Return per-model RMSE and max error of Q factor vs SPICE.

    dfs maps model_name -> DataFrame.  Returns {} when SPICE is absent or has
    no valid measurements.
    """
    if "spice" not in dfs:
        return {}
    spice_fcs, spice_q = compute_q_data(dfs["spice"])
    if len(spice_fcs) == 0:
        return {}
    results = {}
    for model_name, df in dfs.items():
        if model_name == "spice":
            continue
        model_fcs, model_q = compute_q_data(df)
        if len(model_fcs) == 0:
            continue
        # Compare only at cutoff values present in both datasets.
        common = np.intersect1d(np.round(spice_fcs).astype(int),
                                np.round(model_fcs).astype(int))
        if len(common) == 0:
            continue
        s_vals = spice_q[np.isin(np.round(spice_fcs).astype(int), common)]
        m_vals = model_q[np.isin(np.round(model_fcs).astype(int), common)]
        diff = m_vals - s_vals
        results[model_name] = {
            "RMSE": float(np.sqrt(np.mean(diff ** 2))),
            "max |err|": float(np.max(np.abs(diff))),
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
    x_values = []
    y_values = []

    dfs = {}
    for input_file, model_name in zip(input_files, model_names):
        dfs[model_name] = pd.read_csv(input_file)

    ordered_styles = get_ordered_model_styles(model_names)

    for model_name in model_names:
        df = dfs[model_name]
        nominal_fcs, q_values = compute_q_data(df)
        if len(nominal_fcs) == 0:
            continue
        x_values.append(nominal_fcs)
        y_values.append(q_values)
        style = ordered_styles[model_name]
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

    first_df = next(iter(dfs.values()))
    caption = "" if args.no_caption else compose_caption(
        args.figure_label,
        "Fig. 3.",
        "Resonance-Q accuracy relative to the reference ladder filter circuit "
        "simulated in SPICE, "
        f"comparing {format_model_labels(model_names)}. This plot shows the "
        "measured Q factor as a function of the natural cut-off parameter, "
        "revealing how accurately each model reproduces the resonance "
        f"strength at the cut-off position for resonance k = "
        f"{float(first_df['resonance_k'].iloc[0]):.4g} and sampling rate "
        f"{float(first_df['sampling_rate'].iloc[0])/1000:.0f} kHz."
    )

    draw_single_panel_caption(fig, caption)
    fig.savefig(output_file, dpi=200)
    print(f'wrote: {output_file}')

    from testbench.plot import print_metrics
    print_metrics("linear_resonance_gain", "Q factor RMSE vs SPICE",
                  compute_metrics(dfs))

    if args.show:
        plt.show()
    else:
        plt.close(fig)
