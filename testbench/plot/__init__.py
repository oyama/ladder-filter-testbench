"""Plot package.  Sets matplotlib cache directories and exposes shared style utilities."""

import os
from pathlib import Path

import numpy as np

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BUILD_DIR = ROOT_DIR / "build"

os.environ.setdefault("MPLCONFIGDIR", str(BUILD_DIR / "tmp" / "mplconfig"))
os.environ.setdefault("XDG_CACHE_HOME", str(BUILD_DIR / "tmp" / "xdg-cache"))

# matplotlib must be imported AFTER setting MPLCONFIGDIR/XDG_CACHE_HOME so
# that it picks up the custom cache directories on first import.
import matplotlib as mpl
from scipy.signal import get_window

from .styles import HARMONIC_COLORS, MODEL_ORDER, MODEL_STYLES, get_model_style

# Half-power point: 10 * log10(2) ≈ 3.01 dB
DB_3 = 10.0 * np.log10(2.0)

__all__ = [
    "MODEL_ORDER",
    "MODEL_STYLES",
    "get_model_style",
    "HARMONIC_COLORS",
    "apply_plot_style",
    "print_metrics",
    "measure_harmonics",
    "harmonics_relative_db",
    "summarize_linear_metrics_db",
    "summarize_harmonic_metrics_percent",
    "harmonic_linestyle",
    "multi_panel_figsize",
    "paper_layout",
    "DB_3",
    "default_case_input_paths",
    "default_case_output_path",
]


def default_case_input_paths(build_dir, case_name, model="spice"):
    """Return the default single-model input CSV path list for a case."""
    return [build_dir / "results" / case_name / f"{model}.csv"]


def default_case_output_path(build_dir, case_name, figure_num):
    """Return the default output figure path for a case."""
    return build_dir / "results" / case_name / f"Figure_{figure_num}.png"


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
        parts = []
        for key, value in metrics[model_name].items():
            if key == "Table Linear (dB)":
                parts.append(f"{key}: {value:.3f}")
            elif key.startswith("Table ") and key.endswith("(% H1)"):
                parts.append(f"{key}: {value:.2f}")
            else:
                parts.append(f"{key}: {value:.3f}")
        print(f"  {model_name:<{col}}  " + "   ".join(parts))


def prepend_metric_summary(metrics, label, summary_fn):
    """Return a copy of metrics with one derived summary value inserted first.

    summary_fn receives the per-model metric dict and must return a float.
    Models for which summary_fn raises are left unchanged.
    """
    summarized = {}
    for model_name, row in metrics.items():
        try:
            summary_value = float(summary_fn(row))
        except (KeyError, TypeError, ValueError):
            summarized[model_name] = dict(row)
            continue
        summarized[model_name] = {label: summary_value, **row}
    return summarized


def summarize_linear_metrics_db(metrics_row):
    return float(np.sqrt(metrics_row["bias (dB)"] ** 2 + metrics_row["std (dB)"] ** 2))


def summarize_harmonic_metrics_percent(metrics_row):
    return float(100.0 * np.mean(list(metrics_row.values())))


def apply_plot_style(paper=False):
    if paper:
        size_params = {
            "font.size": 8,
            "axes.labelsize": 8,
            "axes.titlesize": 8,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "legend.fontsize": 7,
            "lines.linewidth": 0.8,
            "grid.linewidth": 0.4,
        }
    else:
        size_params = {
            "font.size": 11,
            "axes.labelsize": 11,
            "axes.titlesize": 12,
            "xtick.labelsize": 10,
            "ytick.labelsize": 10,
            "legend.fontsize": 10,
            "lines.linewidth": 1.0,
            "grid.linewidth": 0.5,
        }
    mpl.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "mathtext.fontset": "dejavuserif",
            **size_params,
            "axes.linewidth": 0.6,
            "xtick.major.width": 0.8,
            "ytick.major.width": 0.8,
            "xtick.minor.width": 0.6,
            "ytick.minor.width": 0.6,
            "xtick.direction": "in",
            "ytick.direction": "in",
            "grid.alpha": 0.3,
            "legend.frameon": False,
            "figure.autolayout": False,
        }
    )


def measure_harmonics(signal, fs, fundamental, *, n_harmonics, bin_width):
    """Return windowed FFT peak amplitudes for H1..Hn."""
    n = len(signal)
    window = get_window("hann", n)
    spectrum = np.fft.rfft(signal * window)
    mag = np.abs(spectrum) * 2.0 / window.sum()
    df = fs / n

    amplitudes = []
    for h in range(1, n_harmonics + 1):
        f_h = fundamental * h
        if f_h >= fs / 2.0:
            amplitudes.append(np.nan)
            continue
        center = int(round(f_h / df))
        lo = max(1, center - bin_width)
        hi = min(len(mag) - 1, center + bin_width)
        amplitudes.append(float(np.max(mag[lo : hi + 1])))
    return amplitudes


def harmonics_relative_db(amplitudes):
    """Convert linear H1..Hn amplitudes to dB relative to H1."""
    h1 = amplitudes[0]
    if not np.isfinite(h1) or h1 <= 0:
        return [np.nan] * len(amplitudes)
    return [
        np.nan if np.isnan(amp) or amp <= 0 else 20.0 * np.log10(amp / h1) for amp in amplitudes
    ]


def harmonic_linestyle(harmonic_number):
    return "solid" if harmonic_number % 2 != 0 else (0, (1, 1))


def paper_layout(fig, h_pad=0.5, w_pad=0.3):
    """Call tight_layout with paper-appropriate padding (replaces subplots_adjust in paper mode)."""
    fig.tight_layout(pad=0.4, h_pad=h_pad, w_pad=w_pad)


def multi_panel_figsize(
    nrows,
    ncols,
    *,
    paper=False,
    panel_width=None,
    panel_height=None,
    extra_width=None,
    extra_height=None,
):
    if paper:
        if panel_width is None:
            panel_width = 1.6
        if panel_height is None:
            panel_height = 1.35
        if extra_width is None:
            extra_width = 0.3
        if extra_height is None:
            extra_height = 0.4
    else:
        if panel_width is None:
            panel_width = 5.2
        if panel_height is None:
            panel_height = 2.8
        if extra_width is None:
            extra_width = 0.8
        if extra_height is None:
            extra_height = 0.9
    return (
        extra_width + panel_width * ncols,
        extra_height + panel_height * nrows,
    )
