"""Plot package.  Sets matplotlib cache directories and exposes shared style utilities."""

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BUILD_DIR = ROOT_DIR / "build"

os.environ.setdefault("MPLCONFIGDIR", str(BUILD_DIR / "tmp" / "mplconfig"))
os.environ.setdefault("XDG_CACHE_HOME", str(BUILD_DIR / "tmp" / "xdg-cache"))

import matplotlib as mpl

from .styles import MODEL_ORDER, MODEL_STYLES, get_model_style

# Half-power point in dB: 10 * log10(2) = 3.010299956639812
DB_3 = 3.010299956639812

__all__ = ["MODEL_ORDER", "MODEL_STYLES", "get_model_style", "apply_plot_style", "print_metrics", "DB_3"]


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
