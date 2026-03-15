#!/usr/bin/env python3
"""Assemble nonlinear_harmonic_evolution WAVs into one captioned MP4."""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
import tempfile
import struct
import wave
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
AUDIO_DIR = ROOT_DIR / "build" / "audio"
DEFAULT_OUTPUT = AUDIO_DIR / "nonlinear_harmonic_evolution.mp4"
FONT_FILE = Path("/System/Library/Fonts/Helvetica.ttc")

MODEL_ORDER = [
    "spice",
    "huovilainen2004",
    "dangelo2014",
    "juce_io_scaled",
    "daisy_io_scaled",
    "mystran2012_sat_scaled",
]

MODEL_LABELS = {
    "spice": "SPICE (reference)",
    "huovilainen2004": "Huovilainen 2004",
    "dangelo2014": "D'Angelo 2014",
    "juce_io_scaled": "JUCE (I/O scaled)",
    "daisy_io_scaled": "DaisySP (I/O scaled)",
    "mystran2012_sat_scaled": "mystran 2012 (sat scaled)",
}

FREQ_HZ = 65.41
CUTOFF_HZ = 1000.0
RESONANCE_K = 0.0
N_AMPS = 5
AMP_MIN = 0.001
AMP_MAX = 0.390
SEGMENT_S = 1.0
SILENCE_S = 0.5
MODEL_GAP_S = 1.0
LEAD_SILENCE_S = 1.0
HEADER_DISPLAY_S = 0.5
REFERENCES_S = 0.5
TRAIL_SILENCE_S = 0.5
REFERENCES_TEXT = "\n".join([
    "References",
    "",
    "ngspice Simulator — ngspice.sourceforge.io",
    "Huovilainen (DAFx-04, 2004) — Non-Linear Digital Implementation of the Moog Ladder Filter",
    "D'Angelo & Välimäki (IEEE/ACM TASLP, 2014) — Generalized Moog Ladder Filter: Part II —",
    "  Explicit Nonlinear Model through a Novel Delay-Free Loop Implementation Method",
    "JUCE Framework — github.com/juce-framework/JUCE",
    "DaisySP Library — github.com/electro-smith/DaisySP",
    "Voipio/mystran (KVR Audio Forum, 2012) — Cheap Non-Linear Zero-Delay Filters",
])
_REFERENCES_MARKER = "__references__"
CLOSING_S = 0.5
CLOSING_TEXT = "Hear the difference?\nWhich sounded best?"
_CLOSING_MARKER = "__closing__"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a captioned MP4 from build/audio/nonlinear_harmonic_evolution WAVs.",
    )
    parser.add_argument(
        "--audio-dir",
        type=Path,
        default=AUDIO_DIR,
        help="directory containing per-model WAV files",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="output MP4 path",
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=MODEL_ORDER,
        help="model stems to include, in playback order",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=1920,
        help="video width",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=1080,
        help="video height",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=30,
        help="video frame rate",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the ffmpeg command without executing it",
    )
    return parser.parse_args()


def wav_duration_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        frames = handle.getnframes()
        rate = handle.getframerate()
    return frames / rate


def wav_properties(path: Path) -> tuple[int, int, int]:
    with wave.open(str(path), "rb") as handle:
        return handle.getframerate(), handle.getnchannels(), handle.getsampwidth()


def resample_wav(src_path: Path, dst_path: Path, sample_rate: int) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(src_path),
        "-ar",
        str(sample_rate),
        str(dst_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ffmpeg_escape(text: str) -> str:
    return (
        text.replace("\\", r"\\")
        .replace(":", r"\:")
        .replace("'", "\u2019")
        .replace(",", r"\,")
        .replace("[", r"\[")
        .replace("]", r"\]")
        .replace("%", r"\%")
    )


def make_amplitudes() -> list[float]:
    if N_AMPS == 1:
        return [AMP_MIN]
    return [
        AMP_MIN + (AMP_MAX - AMP_MIN) * index / (N_AMPS - 1)
        for index in range(N_AMPS)
    ]


def build_base_caption() -> str:
    return "\n".join(
        [
            "This demo compares the analog SPICE circuit simulation with",
            'several digital "Ladder Filter" implementations as their harmonic',
            "structure diverges with input level.",
            f"Measured with a {FREQ_HZ:.2f} Hz (C2) saw input, cutoff {CUTOFF_HZ:.0f} Hz,",
            f"resonance k={RESONANCE_K:.0f}; volume is matched across models",
            "so only tonal character differs.",
        ]
    )


def build_model_caption(model_name: str) -> tuple[str, str]:
    """Return (main_label, paren_label); paren_label is empty if no parenthetical."""
    label = MODEL_LABELS.get(model_name, model_name)
    if "(" in label:
        main, paren = label.split("(", 1)
        return main.rstrip(), "(" + paren
    return label, ""


def build_state_caption(amp_index: int, amp: float) -> str:
    return f"Input amplitude: {amp:.3f} V"


def build_ffconcat_file(audio_paths: list[Path]) -> str:
    lines = ["ffconcat version 1.0"]
    for path in audio_paths:
        lines.append(f"file {shlex.quote(str(path.resolve()))}")
    return "\n".join(lines) + "\n"


def write_silence_wav(path: Path, sample_rate: int, channels: int, sample_width: int, duration: float) -> None:
    frame_count = int(round(sample_rate * duration))
    silent_frame = struct.pack("<h", 0) * channels if sample_width == 2 else b"\x00" * sample_width * channels
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(sample_width)
        handle.setframerate(sample_rate)
        handle.writeframes(silent_frame * frame_count)


def add_drawtext(
    source_label: str,
    dest_label: str,
    text: str,
    *,
    fontsize: int,
    x: str,
    y: str,
    enable: str | None = None,
) -> str:
    parts = [
        f"[{source_label}]drawtext=",
        f"fontfile='{ffmpeg_escape(str(FONT_FILE))}':",
        "fontcolor=white:",
        f"fontsize={fontsize}:",
        "line_spacing=18:",
        f"text='{ffmpeg_escape(text)}':",
        f"x={x}:",
        f"y={y}",
    ]
    if enable is not None:
        parts.append(f":enable='{enable}'")
    parts.append(f"[{dest_label}]")
    return "".join(parts)


def build_filter(segment_paths: list[Path], model_names: list[str | None], width: int, height: int, fps: int) -> str:
    sections: list[str] = []
    amplitudes = make_amplitudes()

    for index, path in enumerate(segment_paths):
        duration = wav_duration_seconds(path)
        sections.append(f"color=c=black:s={width}x{height}:r={fps}:d={duration}[base{index}]")

        current_label = f"base{index}"

        if index == 0:
            header_label = f"header{index}"
            sections.append(
                add_drawtext(
                    current_label,
                    header_label,
                    build_base_caption(),
                    fontsize=54,
                    x="w*0.08",
                    y="(h-text_h)/2",
                    enable=f"between(t,0,{HEADER_DISPLAY_S})",
                )
            )
            current_label = header_label

        model_name = model_names[index]
        if model_name is None:
            sections.append(f"[{current_label}]copy[v{index}]")
            continue

        if model_name == _REFERENCES_MARKER:
            ref_label = f"references{index}"
            sections.append(
                add_drawtext(
                    current_label,
                    ref_label,
                    REFERENCES_TEXT,
                    fontsize=40,
                    x="w*0.08",
                    y="(h-text_h)/2",
                )
            )
            sections.append(f"[{ref_label}]copy[v{index}]")
            continue

        if model_name == _CLOSING_MARKER:
            closing_label = f"closing{index}"
            sections.append(
                add_drawtext(
                    current_label,
                    closing_label,
                    CLOSING_TEXT,
                    fontsize=120,
                    x="(w-text_w)/2",
                    y="(h-text_h)/2",
                )
            )
            sections.append(f"[{closing_label}]copy[v{index}]")
            continue

        main_caption, paren_caption = build_model_caption(model_name)
        model_label = f"model{index}"
        sections.append(
            add_drawtext(
                current_label,
                model_label,
                main_caption,
                fontsize=200,
                x="(w-text_w)/2",
                y="(h-text_h)/2",
            )
        )
        current_label = model_label

        if paren_caption:
            paren_label = f"modelparen{index}"
            sections.append(
                add_drawtext(
                    current_label,
                    paren_label,
                    paren_caption,
                    fontsize=72,
                    x="(w-text_w)/2",
                    y="h*0.64",
                )
            )
            current_label = paren_label

        for amp_index, amp in enumerate(amplitudes):
            play_start = amp_index * (SEGMENT_S + SILENCE_S)
            hold_end = min(duration, (amp_index + 1) * (SEGMENT_S + SILENCE_S))
            next_label = f"play{index}_{amp_index}"
            sections.append(
                add_drawtext(
                    current_label,
                    next_label,
                    build_state_caption(amp_index, amp),
                    fontsize=78,
                    x="(w-text_w)/2",
                    y="h*0.73",
                    enable=f"between(t,{play_start:.3f},{hold_end:.3f})",
                )
            )
            current_label = next_label

        sections.append(f"[{current_label}]copy[v{index}]")

    video_inputs = "".join(f"[v{index}]" for index in range(len(segment_paths)))
    sections.append(f"{video_inputs}concat=n={len(segment_paths)}:v=1:a=0[vout]")
    return ";".join(sections)


def main() -> int:
    args = parse_args()

    audio_paths = [args.audio_dir / f"{model}.wav" for model in args.models]
    missing = [path for path in audio_paths if not path.exists()]
    if missing:
        for path in missing:
            print(f"missing: {path}", file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp_dir_name:
        tmp_dir = Path(tmp_dir_name)
        rates = [wav_properties(path)[0] for path in audio_paths]
        sample_rate = max(rates)

        prepared_audio_paths: list[Path] = []
        channels = 1
        sample_width = 2
        for index, audio_path in enumerate(audio_paths):
            rate, channels, sample_width = wav_properties(audio_path)
            if rate == sample_rate:
                prepared_audio_paths.append(audio_path)
                continue

            converted_path = tmp_dir / f"resampled_{index}_{audio_path.name}"
            resample_wav(audio_path, converted_path, sample_rate)
            prepared_audio_paths.append(converted_path)

        silence_path = tmp_dir / "model_gap.wav"
        write_silence_wav(silence_path, sample_rate, channels, sample_width, MODEL_GAP_S)
        lead_silence_path = tmp_dir / "lead_silence.wav"
        write_silence_wav(lead_silence_path, sample_rate, channels, sample_width, LEAD_SILENCE_S)
        trail_silence_path = tmp_dir / "trail_silence.wav"
        write_silence_wav(trail_silence_path, sample_rate, channels, sample_width, TRAIL_SILENCE_S)
        references_path = tmp_dir / "references.wav"
        write_silence_wav(references_path, sample_rate, channels, sample_width, REFERENCES_S)
        closing_path = tmp_dir / "closing.wav"
        write_silence_wav(closing_path, sample_rate, channels, sample_width, CLOSING_S)

        segment_paths: list[Path] = [lead_silence_path]
        model_names: list[str | None] = [None]
        for index, (model_name, audio_path) in enumerate(zip(args.models, prepared_audio_paths)):
            segment_paths.append(audio_path)
            model_names.append(model_name)
            is_last = index == len(args.models) - 1
            segment_paths.append(trail_silence_path if is_last else silence_path)
            model_names.append(None)
        segment_paths.append(references_path)
        model_names.append(_REFERENCES_MARKER)
        segment_paths.append(closing_path)
        model_names.append(_CLOSING_MARKER)

        filter_complex = build_filter(segment_paths, model_names, args.width, args.height, args.fps)
        concat_path = tmp_dir / "segments.ffconcat"
        concat_path.write_text(build_ffconcat_file(segment_paths))

        cmd = [
            "ffmpeg",
            "-y",
            "-safe",
            "0",
            "-f",
            "concat",
            "-i",
            str(concat_path),
            "-filter_complex",
            filter_complex,
            "-map",
            "[vout]",
            "-map",
            "0:a",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            str(args.output),
        ]

        if args.dry_run:
            print(shlex.join(cmd))
            print(f"temporary concat file:        {concat_path}")
            print(f"temporary model_gap wav:      {silence_path}")
            print(f"temporary lead_silence wav:   {lead_silence_path}")
            print(f"temporary trail_silence wav:  {trail_silence_path}")
            print(f"temporary references wav:     {references_path}")
            print(f"temporary closing wav:        {closing_path}")
            return 0

        print(f"writing: {args.output}")
        subprocess.run(cmd, check=True)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
