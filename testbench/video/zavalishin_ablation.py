"""Shared metadata for Zavalishin common-core structure ablation videos."""

from __future__ import annotations


STRUCTURE_ABLATION_MODEL_ORDER = [
    "spice",
    "zavalishin2012",
    "zavalishin2012_atan",
    "zavalishin2012_softclip",
    "zavalishin2012_boundary_in_fb",
    "zavalishin2012_boundary_in",
    "zavalishin2012_ablate_stage12",
    "zavalishin2012_ablate_stage13",
    "zavalishin2012_ablate_stage14",
    "zavalishin2012_ablate_stage23",
    "zavalishin2012_ablate_stage24",
    "zavalishin2012_ablate_stage34",
    "zavalishin2012_ablate_stage123",
    "zavalishin2012_ablate_stage124",
    "zavalishin2012_ablate_stage134",
    "zavalishin2012_ablate_stage234",
]

STRUCTURE_ABLATION_LABELS = {
    "zavalishin2012": "Zavalishin 2012",
    "zavalishin2012_atan": "Zavalishin 2012",
    "zavalishin2012_softclip": "Zavalishin 2012",
    "zavalishin2012_boundary_in_fb": "Zavalishin 2012",
    "zavalishin2012_boundary_in": "Zavalishin 2012",
    "zavalishin2012_ablate_stage12": "Zavalishin 2012",
    "zavalishin2012_ablate_stage13": "Zavalishin 2012",
    "zavalishin2012_ablate_stage14": "Zavalishin 2012",
    "zavalishin2012_ablate_stage23": "Zavalishin 2012",
    "zavalishin2012_ablate_stage24": "Zavalishin 2012",
    "zavalishin2012_ablate_stage34": "Zavalishin 2012",
    "zavalishin2012_ablate_stage123": "Zavalishin 2012",
    "zavalishin2012_ablate_stage124": "Zavalishin 2012",
    "zavalishin2012_ablate_stage134": "Zavalishin 2012",
    "zavalishin2012_ablate_stage234": "Zavalishin 2012",
}

STRUCTURE_ABLATION_PAREN_LABELS = {
    "zavalishin2012": "(baseline)",
    "zavalishin2012_atan": "(ablation)",
    "zavalishin2012_softclip": "(ablation)",
    "zavalishin2012_boundary_in_fb": "(ablation)",
    "zavalishin2012_boundary_in": "(ablation)",
    "zavalishin2012_ablate_stage12": "(ablation)",
    "zavalishin2012_ablate_stage13": "(ablation)",
    "zavalishin2012_ablate_stage14": "(ablation)",
    "zavalishin2012_ablate_stage23": "(ablation)",
    "zavalishin2012_ablate_stage24": "(ablation)",
    "zavalishin2012_ablate_stage34": "(ablation)",
    "zavalishin2012_ablate_stage123": "(ablation)",
    "zavalishin2012_ablate_stage124": "(ablation)",
    "zavalishin2012_ablate_stage134": "(ablation)",
    "zavalishin2012_ablate_stage234": "(ablation)",
}

STRUCTURE_ABLATION_STRUCTURE_LABELS = {
    "zavalishin2012": "1+4 distributed tanh, ZDF/TPT",
    "zavalishin2012_atan": "1+4 distributed atan, ZDF/TPT",
    "zavalishin2012_softclip": "1+4 distributed soft clip, ZDF/TPT",
    "zavalishin2012_boundary_in_fb": "tanh(in)+tanh(FB), 4 linear sections",
    "zavalishin2012_boundary_in": "tanh(in+FB), 4 linear sections",
    "zavalishin2012_ablate_stage12": "stages 1, 2 linearized",
    "zavalishin2012_ablate_stage13": "stages 1, 3 linearized",
    "zavalishin2012_ablate_stage14": "stages 1, 4 linearized",
    "zavalishin2012_ablate_stage23": "stages 2, 3 linearized",
    "zavalishin2012_ablate_stage24": "stages 2, 4 linearized",
    "zavalishin2012_ablate_stage34": "stages 3, 4 linearized",
    "zavalishin2012_ablate_stage123": "stages 1, 2, 3 linearized",
    "zavalishin2012_ablate_stage124": "stages 1, 2, 4 linearized",
    "zavalishin2012_ablate_stage134": "stages 1, 3, 4 linearized",
    "zavalishin2012_ablate_stage234": "stages 2, 3, 4 linearized",
}
