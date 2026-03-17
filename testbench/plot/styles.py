import matplotlib as mpl

cmap = mpl.colormaps["tab10"]

MODEL_ORDER = [
    "spice",
    "huovilainen2004",
    "zavalishin2012",
    "dangelo2014",
    "faust",
    "juce",
    "teensy",
    "daisy",
    "csound",
    "mystran2012",
    "juce_io_scaled",
    "teensy_io_scaled",
    "daisy_io_scaled",
    "mystran2012_sat_scaled",
]

MODEL_STYLES = {
    # Reference
    "spice": {
        "label": "SPICE",
        "color": "black",
        "linewidth": 2.0,
        "linestyle": "solid",
    },
    # Paper / book-based models — solid lines, sequential tab10 colours
    "huovilainen2004": {
        "label": "Huovilainen 2004",
        "color": cmap(0),
        "linewidth": 0.8,
        "linestyle": "-",
    },
    "zavalishin2012": {
        "label": "Zavalishin 2012",
        "color": cmap(1),
        "linewidth": 0.8,
        "linestyle": "-",
    },
    "dangelo2014": {
        "label": "D'Angelo 2014",
        "color": cmap(2),
        "linewidth": 0.8,
        "linestyle": "-",
    },
    # Library implementations — dash-dot / dashed lines
    "faust": {
        "label": "FAUST ve.moogLadder",
        "color": "mediumpurple",
        "linewidth": 0.8,
        "linestyle": "--",
    },
    "juce": {
        "label": "JUCE",
        "color": cmap(3),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "teensy": {
        "label": "Teensy",
        "color": cmap(4),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "daisy": {
        "label": "Daisy",
        "color": cmap(5),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "csound": {
        "label": "Csound (moogladder)",
        "color": cmap(6),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    # Forum-post models — dotted lines
    "mystran2012": {
        "label": "Mystran 2012",
        "color": cmap(7),
        "linewidth": 0.8,
        "linestyle": ":",
    },
    # Scaled variants of library implementations — dash-dot lines
    "juce_io_scaled": {
        "label": "JUCE (I/O scaled)",
        "color": cmap(8),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "teensy_io_scaled": {
        "label": "Teensy (I/O scaled)",
        "color": cmap(9),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "daisy_io_scaled": {
        "label": "Daisy (I/O scaled)",
        "color": cmap(0),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    # Scaled variant of forum-post model — dotted, same colour as base
    "mystran2012_sat_scaled": {
        "label": "Mystran 2012 (sat scaled)",
        "color": cmap(7),
        "linewidth": 0.8,
        "linestyle": ":",
    },
}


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
            style["label"] = f'{style["label"]} @{sampling_rate}'
        return style
    return {
        "label": model_name,
        "color": "gray",
        "linewidth": 0.8,
        "linestyle": ":",
    }
