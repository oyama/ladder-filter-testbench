"""Plot package.  Sets matplotlib cache directories and exposes shared style utilities."""

import os
import textwrap
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BUILD_DIR = ROOT_DIR / "build"

os.environ.setdefault("MPLCONFIGDIR", str(BUILD_DIR / "tmp" / "mplconfig"))
os.environ.setdefault("XDG_CACHE_HOME", str(BUILD_DIR / "tmp" / "xdg-cache"))

import matplotlib as mpl

from .styles import MODEL_ORDER, MODEL_STYLES, get_model_style, get_ordered_model_styles

# Half-power point in dB: 10 * log10(2) = 3.010299956639812
DB_3 = 3.010299956639812

__all__ = [
    "MODEL_ORDER",
    "MODEL_STYLES",
    "get_model_style",
    "get_ordered_model_styles",
    "apply_plot_style",
    "print_metrics",
    "add_figure_label_argument",
    "compose_caption",
    "format_model_labels",
    "draw_caption",
    "draw_multi_panel_caption",
    "draw_single_panel_caption",
    "harmonic_linestyle",
    "multi_panel_figsize",
    "DB_3",
]


def print_metrics(case_name, description, metrics):
    """Print a compact quantitative metrics table to stdout.

    metrics maps model_name -> {metric_label -> float}.  Models are printed in
    MODEL_ORDER; models absent from metrics are silently skipped.
    """
    base_order = {name: idx for idx, name in enumerate(MODEL_ORDER)}
    present = sorted(
        metrics,
        key=lambda name: (
            base_order.get(name.partition("@")[0], len(MODEL_ORDER)),
            name.partition("@")[2] != "",
            name,
        ),
    )
    if not present:
        return
    col = max(len(m) for m in present)
    print(f"[{case_name}] {description}")
    for model_name in present:
        parts = [f"{k}: {v:.3f}" for k, v in metrics[model_name].items()]
        print(f"  {model_name:<{col}}  " + "   ".join(parts))


def apply_plot_style():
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


def add_figure_label_argument(parser):
    parser.add_argument(
        "--figure-label",
        default=None,
        help='override the caption prefix, e.g. "Fig. 7." or "Supplementary Fig. 3."',
    )
    parser.add_argument(
        "--no-caption",
        action="store_true",
        help="suppress the in-image caption entirely",
    )


def compose_caption(figure_label, default_label, body):
    label = default_label if figure_label is None else figure_label.strip()
    if not label:
        return body
    return f"{label} {body}"


def format_model_labels(model_names):
    labels = [get_model_style(name)["label"] for name in model_names]
    if not labels:
        return ""
    if len(labels) == 1:
        return labels[0]
    if len(labels) == 2:
        return f"{labels[0]} and {labels[1]}"
    return ", ".join(labels[:-1]) + f", and {labels[-1]}"


def draw_caption(fig, caption, *, width, fontsize, bottom_margin, y, x=0.08, linespacing=1.4):
    if not caption:
        return
    wrapped = textwrap.fill(caption, width=width)
    fig.tight_layout(rect=[0, bottom_margin, 1, 1])
    fig.text(x, y, wrapped, ha="left", fontsize=fontsize, linespacing=linespacing)


def draw_multi_panel_caption(fig, caption, *, width=138):
    draw_caption(
        fig,
        caption,
        width=width,
        fontsize=10,
        bottom_margin=0.12,
        y=0.018,
        x=0.03,
    )


def draw_single_panel_caption(fig, caption, *, width=118):
    draw_caption(
        fig,
        caption,
        width=width,
        fontsize=9,
        bottom_margin=0.22,
        y=0.028,
        x=0.03,
    )


def harmonic_linestyle(harmonic_number):
    return "solid" if harmonic_number % 2 != 0 else (0, (4, 2))


def multi_panel_figsize(nrows, ncols, *, panel_width=5.2, panel_height=2.8, extra_width=0.8, extra_height=0.9):
    return (
        extra_width + panel_width * ncols,
        extra_height + panel_height * nrows,
    )
