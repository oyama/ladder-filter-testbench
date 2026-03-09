import matplotlib.pyplot as plt


cmap = plt.cm.tab10


MODEL_STYLES = {
    "spice": {
        "label": "SPICE",
        "color": "black",
        "linewidth": 1.2,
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
        "linestyle": "dotted",
    },
    "daisy": {
        "label": "Daisy",
        "color": cmap(5),
        "linewidth": 0.8,
        "linestyle": "dashdot",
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
