# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Generate WAV audio demos for audio_rate_cutoff_fm.

One WAV per model: a 440 Hz sine drives the ladder filter while the cutoff is
modulated sinusoidally on a log-frequency axis between 20 Hz and 10 kHz.
"""

import subprocess

import numpy as np
import pandas as pd
import scipy.io.wavfile

SWEEP_GAIN = 0.98
FADE_S = 0.005

_TEENSY_MODELS = {"teensy"}
_CASE_NAME = "audio_rate_cutoff_fm"
_INPUT_FREQ_HZ = 440.0
_CUTOFF_MIN_HZ = 20.0
_CUTOFF_MAX_HZ = 10000.0
_RESONANCE_K = 4.0
_INPUT_AMP = 1.0
_RECORD_TIME_S = 0.5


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


def _csv_path(model_name, build_dir):
    return build_dir / "audio" / _CASE_NAME / f"{model_name}.csv"


def _wav_path(model_name, build_dir):
    return build_dir / "audio" / _CASE_NAME / f"{model_name}.wav"


def _resolve_sampling_rate(model_name, sampling_rate):
    return (
        sampling_rate
        if sampling_rate is not None
        else (44100 if model_name in _TEENSY_MODELS else 96000)
    )


def _generate_csv_cpp(model_name, csv_path, root_dir, sampling_rate=None):
    binary = root_dir / "build" / "testbench"
    fs = _resolve_sampling_rate(model_name, sampling_rate)
    cmd = [
        str(binary),
        _CASE_NAME,
        "--models",
        model_name,
        "--sampling-rate",
        str(fs),
        "--input-freq",
        str(_INPUT_FREQ_HZ),
        "--cutoff-start",
        str(_CUTOFF_MIN_HZ),
        "--cutoff-end",
        str(_CUTOFF_MAX_HZ),
        "--resonance-k",
        str(_RESONANCE_K),
        "--input-amp",
        str(_INPUT_AMP),
        "--duration",
        str(_RECORD_TIME_S),
        "--output",
        str(csv_path),
    ]
    subprocess.run(cmd, cwd=root_dir, check=True)


def _generate_csv_spice(csv_path, root_dir, sampling_rate=None):
    import sys

    fs = _resolve_sampling_rate("spice", sampling_rate)
    cmd = [
        sys.executable,
        "-m",
        "testbench.spice",
        _CASE_NAME,
        "--sampling-rate",
        str(fs),
        "--input-freq",
        str(_INPUT_FREQ_HZ),
        "--cutoff-min",
        str(_CUTOFF_MIN_HZ),
        "--cutoff-max",
        str(_CUTOFF_MAX_HZ),
        "--resonance-k",
        str(_RESONANCE_K),
        "--input-amp",
        str(_INPUT_AMP),
        "--record-time",
        str(_RECORD_TIME_S),
        "--output",
        str(csv_path),
    ]
    subprocess.run(cmd, cwd=root_dir, check=True)


def _generate_csv(model_name, csv_path, root_dir, sampling_rate=None):
    if model_name == "spice":
        _generate_csv_spice(csv_path, root_dir, sampling_rate=sampling_rate)
    else:
        _generate_csv_cpp(model_name, csv_path, root_dir, sampling_rate=sampling_rate)
    print(f"wrote: {csv_path}")


def _write_wav(csv_path, wav_path):
    df = pd.read_csv(csv_path)
    fs = int(df["sampling_rate"].iloc[0])
    audio = df["output_v"].to_numpy(dtype=np.float64)

    peak = float(np.max(np.abs(audio)))
    if peak > 0.0:
        audio = audio * (SWEEP_GAIN / peak)

    fade_samples = int(round(FADE_S * fs))
    if fade_samples > 0 and len(audio) >= 2 * fade_samples:
        fade = 0.5 * (1.0 - np.cos(np.pi * np.linspace(0.0, 1.0, fade_samples, endpoint=False)))
        audio[:fade_samples] *= fade
        audio[-fade_samples:] *= fade[::-1]

    audio = np.clip(audio, -1.0, 1.0)
    audio_int16 = (audio * 32767).astype(np.int16)
    scipy.io.wavfile.write(str(wav_path), fs, audio_int16)
    print(f"wrote: {wav_path}")


def generate(model_name, build_dir, root_dir, force=False, sampling_rate=None):
    csv_path = _csv_path(model_name, build_dir)
    wav_path = _wav_path(model_name, build_dir)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    if not csv_path.exists() or force:
        _generate_csv(model_name, csv_path, root_dir, sampling_rate=sampling_rate)

    if not wav_path.exists() or force:
        _write_wav(csv_path, wav_path)
    else:
        print(f"skip (exists): {wav_path}")


def generate_many(model_names, build_dir, root_dir, force=False, sampling_rate=None):
    for model_name in model_names:
        generate(model_name, build_dir, root_dir, force=force, sampling_rate=sampling_rate)
