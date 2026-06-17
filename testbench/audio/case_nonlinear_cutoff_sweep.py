# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Generate WAV audio demos for nonlinear_cutoff_sweep.

One WAV per model: a 2-second C3 sawtooth passes through the ladder filter while
the cut-off frequency sweeps from 20 Hz to 15 kHz at k=3.5. The output is peak-
normalised per file so the sweep character is easy to audition.
"""

import subprocess

import numpy as np
import pandas as pd
import scipy.io.wavfile

SWEEP_GAIN = 0.98
FADE_S = 0.005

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


def _csv_path(model_name, build_dir):
    return build_dir / "audio" / "nonlinear_cutoff_sweep" / f"{model_name}.csv"


def _wav_path(model_name, build_dir):
    return build_dir / "audio" / "nonlinear_cutoff_sweep" / f"{model_name}.wav"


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
        "nonlinear_cutoff_sweep",
        "--models",
        model_name,
        "--sampling-rate",
        str(fs),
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
        "nonlinear_cutoff_sweep",
        "--sampling-rate",
        str(fs),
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
