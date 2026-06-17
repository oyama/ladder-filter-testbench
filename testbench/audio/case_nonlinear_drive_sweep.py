# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Generate WAV audio demos for nonlinear_drive_sweep.

One WAV per model: 5 amplitude levels (sawtooth into ladder filter),
each segment normalised so H1 (fundamental) is constant across models —
harmonic redistribution due to saturation is thus audible as pure timbre
change without loudness bias.
"""

import math
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io.wavfile

# ── Audio parameters ──────────────────────────────────────────────────────────
FREQ_HZ = 65.41  # C2 sawtooth
CUTOFF_HZ = 1000.0
RESONANCE_K = 0.0
N_AMPS = 5  # amplitude steps (linear, 0.001–0.390 V)
SEGMENT_S = 1.0  # each amplitude level plays for this long
SILENCE_S = 0.5  # silence between segments
FADE_S = 0.005  # 5 ms cosine fade suppresses boundary clicks; short enough (<0.1 dB on H1) to keep steady-state character intact
TARGET_H1 = 0.2  # normalisation target for H1 amplitude (fraction of full scale)
MAX_OUTPUT_PEAK = 0.98  # global safety margin against clipping

# Record enough cycles to fill SEGMENT_S without any tiling (+ a few extra for safety).
_RECORD_CYCLES = math.ceil(SEGMENT_S * FREQ_HZ) + 4  # 70 cycles ≈ 1.071 s
_SHARED_INPUT_MARGIN_S = 0.25

_TEENSY_MODELS = {"teensy"}


def default_model_names():
    return [
        "spice",
        "huovilainen2004",
        "dangelo2014",
        "zavalishin2012",
        "zavalishin2012_atan",
        "zavalishin2012_softclip",
        "zavalishin2012_boundary_in_fb",
        "zavalishin2012_boundary_in",
    ]


# ── Paths ─────────────────────────────────────────────────────────────────────


def _csv_path(model_name, build_dir):
    return build_dir / "audio" / "nonlinear_drive_sweep" / f"{model_name}.csv"


def _wav_path(model_name, build_dir):
    return build_dir / "audio" / "nonlinear_drive_sweep" / f"{model_name}.wav"


# ── CSV generation ────────────────────────────────────────────────────────────


def _generate_csv(model_name, csv_path, root_dir, sampling_rate=None):
    fs = _resolve_sampling_rate(model_name, sampling_rate)
    _generate_csv_shared_input(model_name, csv_path, root_dir, fs)


def _resolve_sampling_rate(model_name, sampling_rate):
    return (
        sampling_rate
        if sampling_rate is not None
        else (44100 if model_name in _TEENSY_MODELS else 96000)
    )


def _shared_input_dir(build_dir):
    return build_dir / "tmp" / "audio" / "nonlinear_drive_sweep_inputs"


def _make_shared_input_signal(fs, amp):
    total_samples = int(round((SEGMENT_S + 2.0 * _SHARED_INPUT_MARGIN_S) * fs))
    n = np.arange(total_samples, dtype=np.float64)
    phase = np.mod(FREQ_HZ * (n / float(fs)), 1.0)
    signal = amp * (2.0 * phase - 1.0)
    time_s = n / float(fs)
    return pd.DataFrame(
        {
            "time_s": time_s,
            "input_v": signal,
        }
    )


def _write_shared_input_csv(path, fs, amp):
    path.parent.mkdir(parents=True, exist_ok=True)
    _make_shared_input_signal(fs, amp).to_csv(path, index=False)


def _combine_step_csvs(step_csv_paths, output_csv):
    frames = [pd.read_csv(path) for path in step_csv_paths]
    pd.concat(frames, ignore_index=True).to_csv(output_csv, index=False)


def _generate_csv_cpp(
    model_name, csv_path, root_dir, sampling_rate=None, input_csv=None, input_amp=None
):
    binary = root_dir / "build" / "testbench"
    fs = _resolve_sampling_rate(model_name, sampling_rate)
    cmd = [
        str(binary),
        "nonlinear_drive_sweep",
        "--models",
        model_name,
        "--input-freq",
        str(FREQ_HZ),
        "--cutoff",
        str(CUTOFF_HZ),
        "--resonance-k",
        str(RESONANCE_K),
        "--n-amps",
        str(N_AMPS),
        "--record-cycles",
        str(_RECORD_CYCLES),
        "--sampling-rate",
        str(fs),
        "--output",
        str(csv_path),
    ]
    if input_csv is not None:
        cmd.extend(["--input-csv", str(input_csv), "--input-amp", str(input_amp)])
    subprocess.run(cmd, cwd=root_dir, check=True)


def _generate_csv_spice(csv_path, root_dir, sampling_rate=None, input_csv=None, input_amp=None):
    import sys

    fs = _resolve_sampling_rate("spice", sampling_rate)
    cmd = [
        sys.executable,
        "-m",
        "testbench.spice",
        "nonlinear_drive_sweep",
        "--output",
        str(csv_path),
        "--input-freq",
        str(FREQ_HZ),
        "--cutoff",
        str(CUTOFF_HZ),
        "--resonance-k",
        str(RESONANCE_K),
        "--n-amps",
        str(N_AMPS),
        "--record-cycles",
        str(_RECORD_CYCLES),
        "--sampling-rate",
        str(fs),
    ]
    if input_csv is not None:
        cmd.extend(["--input-csv", str(input_csv), "--input-amp", str(input_amp)])
    subprocess.run(cmd, cwd=root_dir, check=True)


def _generate_csv_shared_input(model_name, csv_path, root_dir, fs):
    amps = np.linspace(0.001, 0.390, N_AMPS).tolist()
    input_dir = _shared_input_dir(root_dir / "build")
    input_paths = []
    for step_index, amp in enumerate(amps):
        input_path = input_dir / f"fs{fs:g}_step{step_index + 1:02d}_a{amp:.6f}.csv"
        if not input_path.exists():
            _write_shared_input_csv(input_path, fs, amp)
        input_paths.append((amp, input_path))

    with tempfile.TemporaryDirectory(dir=csv_path.parent) as temp_dir_str:
        temp_dir = Path(temp_dir_str)
        step_csv_paths = []
        for step_index, (amp, input_path) in enumerate(input_paths):
            step_csv = temp_dir / f"{model_name}_step{step_index + 1:02d}.csv"
            if model_name == "spice":
                _generate_csv_spice(
                    step_csv,
                    root_dir,
                    sampling_rate=fs,
                    input_csv=input_path,
                    input_amp=amp,
                )
            else:
                _generate_csv_cpp(
                    model_name,
                    step_csv,
                    root_dir,
                    sampling_rate=fs,
                    input_csv=input_path,
                    input_amp=amp,
                )
            step_csv_paths.append(step_csv)

        _combine_step_csvs(step_csv_paths, csv_path)
        print(f"wrote: {csv_path}")


# ── WAV generation ────────────────────────────────────────────────────────────


def _make_segment(signal, segment_samples, fade_samples):
    """Take a centered steady-state slice and apply cosine fade in/out."""
    start = max(0, (len(signal) - segment_samples) // 2)
    seg = signal[start : start + segment_samples].copy()
    if fade_samples <= 0:
        return seg
    fade = 0.5 * (1.0 - np.cos(np.pi * np.linspace(0.0, 1.0, fade_samples, endpoint=False)))
    seg[:fade_samples] *= fade
    seg[-fade_samples:] *= fade[::-1]
    return seg


def _measure_h1(signal, fs):
    """Return the H1 (fundamental) amplitude via FFT bin lookup."""
    n = len(signal)
    spectrum = np.abs(np.fft.rfft(signal)) * (2.0 / n)
    freq_bin = round(FREQ_HZ * n / fs)
    return float(spectrum[freq_bin])


def _build_segments(csv_path):
    df = pd.read_csv(csv_path)
    fs = int(df["sampling_rate"].iloc[0])

    segment_samples = int(SEGMENT_S * fs)
    silence_samples = int(SILENCE_S * fs)
    fade_samples = int(FADE_S * fs)
    amps = sorted(df["input_amp"].unique())
    segments = []
    for amp in amps:
        mask = np.isclose(df["input_amp"].values, amp, atol=1e-9)
        signal = df.loc[mask, "output_v"].to_numpy(dtype=np.float64)
        seg = _make_segment(signal, segment_samples, fade_samples)
        segments.append(seg)

    return {
        "fs": fs,
        "silence_samples": silence_samples,
        "amps": amps,
        "segments": segments,
    }


def _compute_h1_step_gains(segment_set):
    """Per-model, per-step gains that normalise H1 to TARGET_H1."""
    fs = segment_set["fs"]
    step_gains = []
    for seg in segment_set["segments"]:
        h1 = _measure_h1(seg, fs)
        gain = 1.0 if h1 <= 0.0 else TARGET_H1 / h1
        step_gains.append(gain)

    max_peak = max(
        float(np.max(np.abs(seg * g))) for seg, g in zip(segment_set["segments"], step_gains)
    )
    if max_peak > MAX_OUTPUT_PEAK:
        safety = MAX_OUTPUT_PEAK / max_peak
        step_gains = [g * safety for g in step_gains]

    return step_gains


def _write_wav(wav_path, fs, silence_samples, segments, step_gains):
    silence = np.zeros(silence_samples)
    parts = []
    for i, seg in enumerate(segments):
        if i > 0:
            parts.append(silence)
        parts.append(seg * step_gains[i])
    audio = np.concatenate(parts)

    audio = np.clip(audio, -1.0, 1.0)
    audio_int16 = (audio * 32767).astype(np.int16)
    scipy.io.wavfile.write(str(wav_path), fs, audio_int16)
    print(f"wrote: {wav_path}")


# ── Public entry point ────────────────────────────────────────────────────────


def generate(model_name, build_dir, root_dir, force=False, sampling_rate=None):
    csv_path = _csv_path(model_name, build_dir)
    wav_path = _wav_path(model_name, build_dir)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    if not csv_path.exists() or force:
        _generate_csv(model_name, csv_path, root_dir, sampling_rate=sampling_rate)

    if not wav_path.exists() or force:
        segment_set = _build_segments(csv_path)
        step_gains = _compute_h1_step_gains(segment_set)
        _write_wav(
            wav_path,
            segment_set["fs"],
            segment_set["silence_samples"],
            segment_set["segments"],
            step_gains,
        )
    else:
        print(f"skip (exists): {wav_path}")


def generate_many(model_names, build_dir, root_dir, force=False, sampling_rate=None):
    resolved_rates = {
        model_name: _resolve_sampling_rate(model_name, sampling_rate) for model_name in model_names
    }
    unique_rates = sorted(set(resolved_rates.values()))
    if len(unique_rates) != 1:
        raise ValueError(
            f"shared-input audio generation requires a common sampling rate; got {resolved_rates}"
        )

    csv_paths = {}
    wav_paths = {}
    for model_name in model_names:
        csv_path = _csv_path(model_name, build_dir)
        wav_path = _wav_path(model_name, build_dir)
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        csv_paths[model_name] = csv_path
        wav_paths[model_name] = wav_path

        if not csv_path.exists() or force:
            _generate_csv(model_name, csv_path, root_dir, sampling_rate=resolved_rates[model_name])

    pending = [
        model_name for model_name in model_names if not wav_paths[model_name].exists() or force
    ]
    if not pending:
        for model_name in model_names:
            print(f"skip (exists): {wav_paths[model_name]}")
        return

    segment_sets = [_build_segments(csv_paths[model_name]) for model_name in model_names]
    reference = segment_sets[0]
    for model_name, segment_set in zip(model_names, segment_sets):
        if len(segment_set["amps"]) != len(reference["amps"]):
            raise ValueError(f"amplitude-count mismatch for {model_name}")
        for amp_a, amp_b in zip(segment_set["amps"], reference["amps"]):
            if not np.isclose(amp_a, amp_b, atol=1e-9):
                raise ValueError(f"amplitude-grid mismatch for {model_name}: {amp_a} != {amp_b}")

    for model_name, segment_set in zip(model_names, segment_sets):
        step_gains = _compute_h1_step_gains(segment_set)
        _write_wav(
            wav_paths[model_name],
            segment_set["fs"],
            segment_set["silence_samples"],
            segment_set["segments"],
            step_gains,
        )
