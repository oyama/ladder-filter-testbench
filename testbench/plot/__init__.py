import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BUILD_DIR = ROOT_DIR / "build"

os.environ.setdefault("MPLCONFIGDIR", str(BUILD_DIR / "tmp" / "mplconfig"))
os.environ.setdefault("XDG_CACHE_HOME", str(BUILD_DIR / "tmp" / "xdg-cache"))

import matplotlib as mpl
import matplotlib.pyplot as plt


cmap = plt.cm.tab10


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


MODEL_STYLES = {
    "spice": {
        "label": "SPICE",
        "color": "black",
        "linewidth": 2.0,
        "linestyle": "solid",
    },
    "huovilainen2004": {
        "label": "Huovilainen 2004",
        "color": cmap(0),
        "linewidth": 0.8,
        "linestyle": "-",
    },
    "mystran2012": {
        "label": "Mystran 2012",
        "color": cmap(6),
        "linewidth": 0.8,
        "linestyle": ":",
    },
    "mystran2012_sat_scaled": {
        "label": "Mystran 2012 (sat scaled)",
        "color": cmap(1),
        "linewidth": 0.8,
        "linestyle": ":",
    },
    "dangelo2014": {
        "label": "D'Angelo 2014",
        "color": cmap(2),
        "linewidth": 0.8,
        "linestyle": "-",
    },
    "juce": {
        "label": "JUCE",
        "color": cmap(8),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "juce_io_scaled": {
        "label": "JUCE (I/O scaled)",
        "color": cmap(3),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "teensy": {
        "label": "Teensy",
        "color": cmap(9),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "teensy_io_scaled": {
        "label": "Teensy (I/O scaled)",
        "color": cmap(4),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "daisy": {
        "label": "Daisy",
        "color": cmap(7),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "daisy_io_scaled": {
        "label": "Daisy (I/O scaled)",
        "color": cmap(5),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
}


def get_model_style(model_name):
    key = model_name.lower()
    if key in MODEL_STYLES:
        return MODEL_STYLES[key]
    return {
        "label": model_name,
        "color": 'gray',
        "linewidth": 0.8,
        "linestyle": ":",
    }
