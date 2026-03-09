MODEL_STYLES = {
    "spice": {
        "label": "SPICE",
        "color": "black",
        "linewidth": 1.2,
        "linestyle": "solid",
    },
    "dangelo2014": {
        "label": "D'Angelo 2014",
        "color": "gray",
        "linewidth": 0.8,
        "linestyle": "solid",
    },
    "juce": {
        "label": "JUCE",
        "color": "red",
        "linewidth": 0.8,
        "linestyle": "solid",
    },
    "teensy": {
        "label": "Teensy",
        "color": "gray",
        "linewidth": 0.8,
        "linestyle": "dotted",
    },
    "daisy": {
        "label": "Daisy",
        "color": "gray",
        "linewidth": 0.8,
        "linestyle": "dashdot",
    },
    "huovilainen2004": {
        "label": "Huovilainen 2004",
        "color": "blue",
        "linewidth": 0.8,
        "linestyle": ":",
    },
}


def get_model_style(model_name):
    key = model_name.lower()
    if key in MODEL_STYLES:
        return MODEL_STYLES[key]
    return {
        "label": model_name,
        "color": "gray",
        "linewidth": 0.8,
        "linestyle": "solid",
    }
