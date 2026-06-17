# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Plot saved benchmark CSV data as a model-comparison bar chart."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from testbench.plot import apply_plot_style, default_case_output_path, get_model_style, print_metrics
from testbench.plot.styles import MODEL_ORDER


_CASE_NAME = "benchmark_cpu_occupancy"
_FIGURE_NUM = 1

_METRICS = {
    "cpu_occupancy_percent": {
        "ylabel": "Kernel CPU Occupancy (%)",
        "metric_label": "CPU Occupancy (%)",
        "value_format": "{:.2f}",
    },
    "estimated_cycles_per_iteration": {
        "ylabel": "Cycles per Sample",
        "metric_label": "cycles/sample",
        "value_format": "{:.1f}",
    },
}


def add_arguments(parser):
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="benchmark CSV saved from MCU UART/USB output",
    )
    parser.add_argument(
        "--metric",
        choices=sorted(_METRICS),
        default="cpu_occupancy_percent",
        help="CSV column to visualize",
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


def default_output_path(build_dir):
    return default_case_output_path(build_dir, _CASE_NAME, _FIGURE_NUM)

def _sort_key(model_name):
    base_name = model_name.partition("@")[0]
    try:
        return (MODEL_ORDER.index(base_name), model_name)
    except ValueError:
        return (len(MODEL_ORDER), model_name)


def _load_rows(csv_path, metric_name):
    df = pd.read_csv(csv_path)
    required = {"model_name", metric_name}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"missing required CSV columns: {sorted(missing)}")

    rows = []
    for _, row in df.iterrows():
        model_name = str(row["model_name"])
        metric_value = float(row[metric_name])
        rows.append((model_name, metric_value))
    rows.sort(key=lambda item: _sort_key(item[0]))
    return rows, df


def _title_from_df(df, metric_name):
    board = df["board"].iloc[0] if "board" in df.columns and len(df) else "unknown"
    binary_type = (
        df["binary_type"].iloc[0] if "binary_type" in df.columns and len(df) else "unknown"
    )
    sample_rate_hz = (
        int(df["sample_rate_hz"].iloc[0]) if "sample_rate_hz" in df.columns and len(df) else None
    )
    metric_label = _METRICS[metric_name]["metric_label"]
    if sample_rate_hz is None:
        return f"{board} {binary_type}: {metric_label}"
    return f"Ladder Filter benchmark: {board}, Audio rate {sample_rate_hz} Hz: {metric_label}"


def run(args, root_dir, build_dir):
    del root_dir
    apply_plot_style(paper=True)

    output_file = args.output if args.output is not None else default_output_path(build_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    rows, df = _load_rows(args.input, args.metric)
    if not rows:
        raise ValueError(f"no rows found in {args.input}")

    metric_meta = _METRICS[args.metric]

    row_pitch = 0.68
    bar_height = 0.34
    fig_height = max(1.65, 0.19 * len(rows) + 0.62)
    fig, ax = plt.subplots(figsize=(5.2, fig_height), dpi=400)

    model_names = [model_name for model_name, _ in rows]
    metric_values = [metric_value for _, metric_value in rows]
    labels = [get_model_style(model_name)["label"] for model_name in model_names]
    colors = [get_model_style(model_name)["color"] for model_name in model_names]
    y = np.arange(len(rows)) * row_pitch

    bars = ax.barh(
        y,
        metric_values,
        height=bar_height,
        color=colors,
        edgecolor="black",
        linewidth=0.3,
    )
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_ylim(y[-1] + row_pitch * 0.45, -row_pitch * 0.45)
    ax.set_xlabel(metric_meta["ylabel"])
    ax.set_title(_title_from_df(df, args.metric))
    ax.grid(True, axis="x", alpha=0.3)
    ax.set_axisbelow(True)

    xmax = max(metric_values)
    ax.set_xlim(0.0, xmax * 1.18 if xmax > 0.0 else 1.0)

    text_fmt = metric_meta["value_format"]
    for bar, value in zip(bars, metric_values):
        ax.text(
            bar.get_width() + xmax * 0.015,
            bar.get_y() + bar.get_height() / 2.0,
            text_fmt.format(value),
            va="center",
            ha="left",
        )

    fig.tight_layout(pad=0.4)
    fig.savefig(output_file, dpi=400)
    print(f"wrote: {output_file}")

    print_metrics(
        _CASE_NAME,
        metric_meta["metric_label"],
        {model_name: {metric_meta["metric_label"]: value} for model_name, value in rows},
    )

    if args.show:
        plt.show()
    else:
        plt.close(fig)
