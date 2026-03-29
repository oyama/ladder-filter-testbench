#!/usr/bin/env python3
"""Assemble an ablation-focused nonlinear_cutoff_sweep MP4."""

from __future__ import annotations

from testbench.video import case_nonlinear_cutoff_sweep as base
from testbench.video.zavalishin_ablation import STRUCTURE_ABLATION_MODEL_ORDER


_BASE_CAPTION = "\n".join(
    [
        "This demo isolates the common-core Zavalishin 2012 ablation set",
        "used in the paper during the high-resonance cut-off sweep:",
        "distributed tanh, saturator substitutions, boundary variants,",
        "and partial stage ablations against the same SPICE reference.",
        f"Measured with a {base.FREQ_HZ:.3f} Hz (C3) saw input, resonance k={base.RESONANCE_K:.1f},",
        f"cut-off swept from {base.CUTOFF_START_HZ:.0f} Hz to {base.CUTOFF_END_HZ / 1000:.0f} kHz over {base.SWEEP_S:.1f} s.",
    ]
)
_CLOSING_TEXT = "Hear the ablation.\nWhich sweep stayed closest?"


def build_base_caption() -> str:
    return _BASE_CAPTION


def main() -> int:
    return base.main(
        config=base.VideoCaseConfig(
            description=base.CONFIG.description,
            audio_dir=base.CONFIG.audio_dir,
            default_output=base.ROOT_DIR
            / "build"
            / "audio"
            / "structure_ablation_cutoff_sweep.mp4",
            model_order=STRUCTURE_ABLATION_MODEL_ORDER,
            model_labels=base.CONFIG.model_labels,
            model_structure_labels=base.CONFIG.model_structure_labels,
            header_display_s=base.CONFIG.header_display_s,
            lead_silence_s=base.CONFIG.lead_silence_s,
            model_gap_s=base.CONFIG.model_gap_s,
            trail_silence_s=base.CONFIG.trail_silence_s,
            references_s=base.CONFIG.references_s,
            closing_s=base.CONFIG.closing_s,
            closing_text=_CLOSING_TEXT,
            main_fontsize=base.CONFIG.main_fontsize,
            paren_fontsize=base.CONFIG.paren_fontsize,
            structure_fontsize=base.CONFIG.structure_fontsize,
            references_fontsize=base.CONFIG.references_fontsize,
            closing_fontsize=base.CONFIG.closing_fontsize,
            body_x=base.CONFIG.body_x,
            body_y=base.CONFIG.body_y,
        ),
        base_caption=build_base_caption(),
    )


if __name__ == "__main__":
    raise SystemExit(main())
