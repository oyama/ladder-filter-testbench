# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
import matplotlib as mpl

cmap = mpl.colormaps["tab10"]

# Harmonic colour palette: adjacent harmonics share a colour (H2/H3, H4/H5, …).
# Odd harmonics use solid lines, even harmonics use dashed — see harmonic_linestyle().
HARMONIC_COLORS = [cmap(i // 2) for i in range(10)]  # index 0 → H2, index 8 → H10

MODEL_ORDER = [
    "spice",
    "huovilainen2004",
    "huovilainen2004_float",
    "zavalishin2012",
    "zavalishin2012_float",
    "zavalishin2012_boundary_in",
    "zavalishin2012_linear_in_stage1",
    "zavalishin2012_linear_in_stage2",
    "zavalishin2012_linear_in_stage3",
    "zavalishin2012_linear_in_stage4",
    "zavalishin2012_ablate_stage234",
    "zavalishin2012_ablate_stage24",
    "zavalishin2012_ablate_stage34",
    "zavalishin2012_ablate_stage13",
    "zavalishin2012_ablate_stage14",
    "zavalishin2012_ablate_stage23",
    "zavalishin2012_ablate_stage134",
    "zavalishin2012_ablate_stage124",
    "zavalishin2012_ablate_stage123",
    "zavalishin2012_ablate_stage12",
    "zavalishin2012_boundary_in_fb",
    "zavalishin2012_atan",
    "zavalishin2012_softclip",
    "dangelo2014",
    "darsana2026",
    "mystran2012",
    "mystran2012_float",
    "csound",
    "faust",
    "juce",
    "teensy",
    "daisy",
    "vcvrack",
    "surgext",
    "surgext_type2",
    "puredata",
]

MODEL_STYLES = {
    # Reference
    "spice": {
        "label": "SPICE",
        "color": "black",
        "linewidth": 1.5,
        "linestyle": "solid",
    },
    # Paper / book-based models — solid lines, sequential tab10 colours
    "huovilainen2004": {
        "label": "Huovilainen 2004",
        "color": cmap(0),
        "linewidth": 0.8,
        "linestyle": "-",
    },
    "huovilainen2004_float": {
        "label": "Huovilainen 2004 (float)",
        "color": cmap(0),
        "linewidth": 0.8,
        "linestyle": "--",
    },
    "zavalishin2012": {
        "label": "Zavalishin 2012",
        "color": cmap(0),
        "linewidth": 0.8,
        "linestyle": "-",
    },
    "zavalishin2012_float": {
        "label": "Zavalishin 2012 (float)",
        "color": cmap(0),
        "linewidth": 0.8,
        "linestyle": "--",
    },
    "zavalishin2012_boundary_in": {
        "label": r"$\tanh(\mathrm{in+FB})$",
        "color": cmap(2),
        "linewidth": 0.8,
        "linestyle": (0, (5, 2)),  # long dashes
    },
    "zavalishin2012_linear_in_stage1": {
        "label": "linear in, tanh stage 1",
        "color": cmap(1),
        "linewidth": 0.8,
        "linestyle": (0, (4, 1)),
    },
    "zavalishin2012_linear_in_stage2": {
        "label": "linear in, tanh stage 2",
        "color": cmap(3),
        "linewidth": 0.8,
        "linestyle": (0, (2, 1)),
    },
    "zavalishin2012_linear_in_stage3": {
        "label": "linear in, tanh stage 3",
        "color": cmap(4),
        "linewidth": 0.8,
        "linestyle": (0, (3, 1, 1, 1)),
    },
    "zavalishin2012_linear_in_stage4": {
        "label": "linear in, tanh stage 4",
        "color": cmap(5),
        "linewidth": 0.8,
        "linestyle": (0, (1, 1)),
    },
    "zavalishin2012_ablate_stage234": {
        "label": "ablate stages 2-4",
        "color": cmap(6),
        "linewidth": 0.8,
        "linestyle": (0, (3, 1, 1, 1)),
    },
    "zavalishin2012_ablate_stage24": {
        "label": "ablate stages 2, 4",
        "color": "0.45",
        "linewidth": 0.8,
        "linestyle": (0, (4, 1, 1, 1, 1, 1)),
    },
    "zavalishin2012_ablate_stage34": {
        "label": "ablate stages 3-4",
        "color": cmap(9),
        "linewidth": 0.8,
        "linestyle": (0, (5, 1, 1, 1)),
    },
    "zavalishin2012_ablate_stage13": {
        "label": "ablate stages 1, 3",
        "color": "0.25",
        "linewidth": 0.8,
        "linestyle": (0, (6, 2)),
    },
    "zavalishin2012_ablate_stage14": {
        "label": "ablate stages 1, 4",
        "color": "0.55",
        "linewidth": 0.8,
        "linestyle": (0, (3, 2, 1, 2)),
    },
    "zavalishin2012_ablate_stage23": {
        "label": "ablate stages 2-3",
        "color": "0.15",
        "linewidth": 0.8,
        "linestyle": (0, (1, 2)),
    },
    "zavalishin2012_ablate_stage134": {
        "label": "ablate stages 1, 3, 4",
        "color": cmap(7),
        "linewidth": 0.8,
        "linestyle": (0, (4, 2)),
    },
    "zavalishin2012_ablate_stage124": {
        "label": "ablate stages 1, 2, 4",
        "color": cmap(5),
        "linewidth": 0.8,
        "linestyle": (0, (2, 2)),
    },
    "zavalishin2012_ablate_stage123": {
        "label": "ablate stages 1-3",
        "color": cmap(8),
        "linewidth": 0.8,
        "linestyle": (0, (1, 1)),
    },
    "zavalishin2012_ablate_stage12": {
        "label": "ablate stages 1-2",
        "color": "0.35",
        "linewidth": 0.8,
        "linestyle": (0, (2, 1)),
    },
    "zavalishin2012_boundary_in_fb": {
        "label": r"$\tanh(\mathrm{in})+\tanh(\mathrm{FB})$",
        "color": cmap(4),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "zavalishin2012_atan": {
        "label": "1+4 stage atan",
        "color": cmap(1),
        "linewidth": 0.8,
        "linestyle": "--",
    },
    "zavalishin2012_softclip": {
        "label": "1+4 stage soft clip",
        "color": cmap(3),
        "linewidth": 1.0,
        "linestyle": ":",  # dotted — clearly distinct
    },
    "dangelo2014": {
        "label": "D'Angelo 2014",
        "color": cmap(1),  # orange
        "linewidth": 0.8,
        "linestyle": "--",
    },
    "darsana2026": {
        "label": "Darsana 2026",
        "color": cmap(8),
        "linewidth": 0.8,
        "linestyle": "--",
    },
    "darsana2026_2x": {
        "label": "Darsana 2026 (2x)",
        "color": cmap(8),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "mystran2012": {
        "label": "mystran 2012",
        "color": cmap(9),
        "linewidth": 0.8,
        "linestyle": "-",
    },
    "mystran2012_float": {
        "label": "mystran 2012 (float)",
        "color": cmap(9),
        "linewidth": 0.8,
        "linestyle": "--",
    },
    # Library implementations
    "faust": {
        "label": "FAUST",
        "color": "0.6",
        "linewidth": 0.8,
        "linestyle": "--",
        "alpha": 0.8,
    },
    "csound": {
        "label": "Csound",
        "color": cmap(2),  # green
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "vcvrack": {
        "label": "VCV Rack",
        "color": cmap(4),  # purple
        "linewidth": 0.8,
        "linestyle": (0, (5, 2)),  # long dashes
    },
    "surgext": {
        "label": "Surge XT (RK)",
        "color": cmap(2),  # green
        "linewidth": 0.8,
        "linestyle": (0, (5, 2)),  # long dashes
    },
    "surgext_type2": {
        "label": "Surge XT (Huov)",
        "color": cmap(2),  # green
        "linewidth": 0.8,
        "linestyle": "-",
    },
    "juce": {
        "label": "JUCE",
        "color": cmap(3),  # red — outlier
        "linewidth": 1.0,
        "linestyle": ":",  # dotted — clearly distinct
    },
    "teensy": {
        "label": "Teensy",
        "color": cmap(5),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "daisy": {
        "label": "DaisySP",
        "color": cmap(6),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "puredata": {
        "label": "Pure Data (bob~)",
        "color": cmap(4),        # purple — vcvrack uses same hue with (0,(5,2))
        "linewidth": 0.8,
        "linestyle": (0, (2, 1)),  # short dashes, distinct from vcvrack long dashes
    },
}


def sort_model_names(names):
    """Order names by MODEL_ORDER on the base name; ``name@rate`` follows plain ``name``.

    Names not in MODEL_ORDER sort last, alphabetically.
    """
    base_order = {name: idx for idx, name in enumerate(MODEL_ORDER)}

    def key(name):
        base, _, rate = name.partition("@")
        return (base_order.get(base, len(MODEL_ORDER)), rate != "", name)

    return sorted(names, key=key)


def get_model_style(model_name):
    """Return a plot-style dict for model_name.

    Falls back to a gray dotted line for names not in MODEL_STYLES, using the
    model name as the legend label.
    """
    base_name, _, sampling_rate = model_name.partition("@")
    key = base_name.lower()
    if key in MODEL_STYLES:
        style = dict(MODEL_STYLES[key])
        if sampling_rate:
            style["label"] = f"{style['label']} @{sampling_rate}"
        return style
    return {
        "label": model_name,
        "color": "gray",
        "linewidth": 0.8,
        "linestyle": ":",
    }
