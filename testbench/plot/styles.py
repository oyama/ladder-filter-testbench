import matplotlib as mpl

cmap = mpl.colormaps["tab10"]
line_cycle = ["-", "--", "-.", ":"]

MODEL_ORDER = [
    "spice",
    "huovilainen2004",
    "zavalishin2012",
    "zavalishin2012_stage1",
    "zavalishin2012_atan",
    "zavalishin2012_softclip",
    "dangelo2014",
    "mystran2012",
    "csound",
    "faust",
    "juce",
    "teensy",
    "daisy",
    "vcvrack",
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
    "zavalishin2012_stage1": {
        "label": "Zavalishin 2012 (stage1 tanh)",
        "color": "teal",
        "linewidth": 0.8,
        "linestyle": "--",
    },
    "zavalishin2012_atan": {
        "label": "Zavalishin 2012 (atan)",
        "color": "darkorange",
        "linewidth": 0.8,
        "linestyle": "--",
    },
    "zavalishin2012_softclip": {
        "label": "Zavalishin 2012 (soft clip)",
        "color": "firebrick",
        "linewidth": 0.8,
        "linestyle": "--",
    },
    "dangelo2014": {
        "label": "D'Angelo 2014",
        "color": cmap(2),
        "linewidth": 0.8,
        "linestyle": "-",
    },
    # Library implementations — dash-dot / dashed lines
    "faust": {
        "label": "FAUST (ve.moogLadder)",
        "color": "mediumpurple",
        "linewidth": 0.8,
        "linestyle": "--",
    },
    "juce": {
        "label": "JUCE (dsp::LadderFilter)",
        "color": cmap(3),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "teensy": {
        "label": "Teensy (AudioFilterLadder)",
        "color": cmap(4),
        "linewidth": 0.8,
        "linestyle": "-.",
    },
    "daisy": {
        "label": "DaisySP (LadderFilter)",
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
    "vcvrack": {
        "label": "VCV Rack (Fundamental VCF)",
        "color": cmap(9),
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


def get_ordered_model_styles(model_names):
    """Return overlay styles assigned by display order instead of model id."""
    styles = {}
    non_reference_index = 0
    for model_name in model_names:
        style = dict(get_model_style(model_name))
        base_name = model_name.partition("@")[0].lower()
        if base_name == "spice":
            style["color"] = "black"
            style["linewidth"] = 1.2
            style["linestyle"] = "-"
        else:
            style["color"] = cmap(non_reference_index % 10)
            style["linewidth"] = 1.0
            style["linestyle"] = line_cycle[non_reference_index % len(line_cycle)]
            non_reference_index += 1
        styles[model_name] = style
    return styles
