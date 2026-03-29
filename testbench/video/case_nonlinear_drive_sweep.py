#!/usr/bin/env python3
"""Assemble nonlinear_drive_sweep WAVs into one captioned MP4."""

from __future__ import annotations


from testbench.video.common import ROOT_DIR
from testbench.video.common import VideoCaseConfig
from testbench.video.common import add_drawtext
from testbench.video.common import assemble_video
from testbench.video.zavalishin_ablation import STRUCTURE_ABLATION_LABELS
from testbench.video.zavalishin_ablation import STRUCTURE_ABLATION_PAREN_LABELS
from testbench.video.zavalishin_ablation import STRUCTURE_ABLATION_STRUCTURE_LABELS


AUDIO_DIR = ROOT_DIR / "build" / "audio" / "nonlinear_drive_sweep"

MODEL_ORDER = [
    "spice",
    "huovilainen2004",
    "dangelo2014",
    "csound",
    "vcvrack",
    "juce",
    "zavalishin2012",
    "zavalishin2012_atan",
    "zavalishin2012_softclip",
    "zavalishin2012_boundary_in_fb",
    "zavalishin2012_boundary_in",
]

MODEL_LABELS = {
    "spice": "SPICE (reference)",
    "huovilainen2004": "Huovilainen 2004",
    "dangelo2014": "D'Angelo 2014",
    "csound": "Csound (moogladder)",
    "vcvrack": "VCV Rack (Fundamental VCF)",
    "juce": "JUCE (LadderFilter)",
    **STRUCTURE_ABLATION_LABELS,
}

MODEL_STRUCTURE_LABELS = {
    "spice": "Analog transistor ladder circuit simulation",
    "huovilainen2004": "1+4 tanh stages, 2\u00d7 oversampling",
    "dangelo2014": "1+4 tanh stages, delay-free loops, no oversampling",
    "csound": "1+4 tanh stages, 2\u00d7 oversampling",
    "vcvrack": "1+4 Pad\u00e9-approx. tanh, RK4",
    "juce": "tanh(in) + tanh(FB), 4 linear sections",
    **STRUCTURE_ABLATION_STRUCTURE_LABELS,
}

FREQ_HZ = 65.41
CUTOFF_HZ = 1000.0
RESONANCE_K = 0.0
N_AMPS = 5
AMP_MIN = 0.001
AMP_MAX = 0.390
SEGMENT_S = 1.0
SILENCE_S = 0.5

CONFIG = VideoCaseConfig(
    description="Create a captioned MP4 from build/audio/nonlinear_drive_sweep WAVs.",
    audio_dir=AUDIO_DIR,
    default_output=AUDIO_DIR / "nonlinear_drive_sweep.mp4",
    model_order=MODEL_ORDER,
    model_labels=MODEL_LABELS,
    model_structure_labels=MODEL_STRUCTURE_LABELS,
    header_display_s=0.5,
    lead_silence_s=1.0,
    model_gap_s=1.0,
    trail_silence_s=0.5,
    references_s=0.5,
    closing_s=0.5,
    closing_text="Hear the drive.\nWhich saturated best?",
    main_fontsize=200,
)


def make_amplitudes() -> list[float]:
    if N_AMPS == 1:
        return [AMP_MIN]
    return [AMP_MIN + (AMP_MAX - AMP_MIN) * index / (N_AMPS - 1) for index in range(N_AMPS)]


def build_base_caption() -> str:
    return "\n".join(
        [
            "This demo compares the analog SPICE circuit simulation with",
            'several digital "Ladder Filter" implementations as input drive',
            "increases.",
            f"Measured with a {FREQ_HZ:.2f} Hz (C2) saw input, cutoff {CUTOFF_HZ:.0f} Hz,",
            f"resonance k={RESONANCE_K:.0f}; amplitude sweeps from {AMP_MIN:.3f} V to {AMP_MAX:.3f} V.",
            "H1 (fundamental) is normalised across models so only tonal",
            "character differs.",
        ]
    )


def build_model_caption(model_name: str) -> tuple[str, str]:
    if model_name in STRUCTURE_ABLATION_PAREN_LABELS:
        return MODEL_LABELS.get(model_name, model_name), STRUCTURE_ABLATION_PAREN_LABELS[model_name]
    label = MODEL_LABELS.get(model_name, model_name)
    if "(" in label:
        main, paren = label.split("(", 1)
        return main.rstrip(), "(" + paren
    return label, ""


def build_state_caption(amp: float) -> str:
    return f"Input amplitude: {amp:.3f} V"


def build_state_overlays(_model_name: str, duration: float, current_label: str):
    overlays: list[str] = []
    final_label = current_label
    for amp_index, amp in enumerate(make_amplitudes()):
        play_start = amp_index * (SEGMENT_S + SILENCE_S)
        hold_end = min(duration, (amp_index + 1) * (SEGMENT_S + SILENCE_S))
        next_label = f"{final_label}_amp{amp_index}"
        overlays.append(
            add_drawtext(
                final_label,
                next_label,
                build_state_caption(amp),
                fontsize=78,
                x="(w-text_w)/2",
                y="h*0.85",
                enable=f"between(t,{play_start:.3f},{hold_end:.3f})",
            )
        )
        final_label = next_label
    return overlays, final_label


def main(
    config: VideoCaseConfig = CONFIG,
    *,
    base_caption: str | None = None,
    closing_text: str | None = None,
    model_order: list[str] | None = None,
) -> int:
    effective_config = config
    if closing_text is not None or model_order is not None:
        effective_config = VideoCaseConfig(
            description=config.description,
            audio_dir=config.audio_dir,
            default_output=config.default_output,
            model_order=model_order or config.model_order,
            model_labels=config.model_labels,
            model_structure_labels=config.model_structure_labels,
            header_display_s=config.header_display_s,
            lead_silence_s=config.lead_silence_s,
            model_gap_s=config.model_gap_s,
            trail_silence_s=config.trail_silence_s,
            references_s=config.references_s,
            closing_s=config.closing_s,
            closing_text=closing_text or config.closing_text,
            main_fontsize=config.main_fontsize,
            paren_fontsize=config.paren_fontsize,
            structure_fontsize=config.structure_fontsize,
            references_fontsize=config.references_fontsize,
            closing_fontsize=config.closing_fontsize,
            body_x=config.body_x,
            body_y=config.body_y,
        )
    return assemble_video(
        effective_config,
        base_caption=base_caption or build_base_caption(),
        model_caption_builder=build_model_caption,
        state_caption_builder=build_state_overlays,
    )


if __name__ == "__main__":
    raise SystemExit(main())
