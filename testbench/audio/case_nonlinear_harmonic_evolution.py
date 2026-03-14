"""Generate WAV audio demos for nonlinear_harmonic_evolution.

One WAV per model: 5 amplitude levels (sawtooth into ladder filter),
each segment normalised so H1 (fundamental) is constant — harmonic
redistribution due to saturation is thus audible as pure timbre change.
"""

import math
import subprocess

import numpy as np
import pandas as pd
import scipy.io.wavfile

# ── Audio parameters ──────────────────────────────────────────────────────────
FREQ_HZ      = 65.41   # C2 sawtooth
CUTOFF_HZ    = 1000.0
RESONANCE_K  = 0.0
N_AMPS       = 5       # amplitude steps (linear, 0.001–0.390 V)
SEGMENT_S  = 1.0     # each amplitude level plays for this long
SILENCE_S  = 0.5     # silence between segments
FADE_S     = 0.01    # fade-in / fade-out per segment
TARGET_H1  = 0.2     # normalisation target for H1 amplitude (fraction of full scale)

# Record enough cycles to fill SEGMENT_S without any tiling (+ a few extra for safety).
_RECORD_CYCLES = math.ceil(SEGMENT_S * FREQ_HZ) + 4   # 266 cycles ≈ 1.017 s

_TEENSY_MODELS = {"teensy", "teensy_io_scaled"}


def default_model_names():
    return ["huovilainen2004", "juce_io_scaled", "daisy_io_scaled", "mystran2012_sat_scaled"]


# ── Paths ─────────────────────────────────────────────────────────────────────

def _csv_path(model_name, build_dir):
    return build_dir / "audio" / "nonlinear_harmonic_evolution" / f"{model_name}.csv"


def _wav_path(model_name, build_dir):
    return build_dir / "audio" / "nonlinear_harmonic_evolution" / f"{model_name}.wav"


# ── CSV generation ────────────────────────────────────────────────────────────

def _generate_csv(model_name, csv_path, root_dir):
    if model_name == "spice":
        _generate_csv_spice(csv_path, root_dir)
    else:
        _generate_csv_cpp(model_name, csv_path, root_dir)


def _generate_csv_cpp(model_name, csv_path, root_dir):
    binary = root_dir / "build" / "testbench"
    fs = 44100 if model_name in _TEENSY_MODELS else 48000
    cmd = [
        str(binary),
        "--case", "nonlinear_harmonic_evolution",
        "--model", model_name,
        "--freq", str(FREQ_HZ),
        "--cutoff", str(CUTOFF_HZ),
        "--resonance-k", str(RESONANCE_K),
        "--n-amps", str(N_AMPS),
        "--record-cycles", str(_RECORD_CYCLES),
        "--sampling-rate", str(fs),
        "--output", str(csv_path),
    ]
    subprocess.run(cmd, cwd=root_dir, check=True)


def _generate_csv_spice(csv_path, root_dir):
    import sys
    cmd = [
        sys.executable, "-m", "testbench.spice",
        "--case", "nonlinear_harmonic_evolution",
        "--output", str(csv_path),
        "--input-freq",    str(FREQ_HZ),
        "--cutoff-hz",     str(CUTOFF_HZ),
        "--resonance-k",   str(RESONANCE_K),
        "--n-amps",        str(N_AMPS),
        "--record-cycles", str(_RECORD_CYCLES),
    ]
    subprocess.run(cmd, cwd=root_dir, check=True)


# ── WAV generation ────────────────────────────────────────────────────────────

def _measure_h1(signal, fs, freq_hz, bin_width=3):
    """Return linear amplitude of the fundamental via windowed FFT."""
    window = np.hanning(len(signal))
    mag = np.abs(np.fft.rfft(signal * window)) * 2.0 / window.sum()
    center = int(round(freq_hz / (fs / len(signal))))
    lo = max(1, center - bin_width)
    hi = min(len(mag) - 1, center + bin_width)
    return float(np.max(mag[lo:hi + 1]))


def _make_segment(signal, segment_samples, fade_samples):
    """Trim signal to segment_samples and apply cosine fade in/out."""
    seg = signal[:segment_samples].copy()
    fade = 0.5 * (1.0 - np.cos(np.pi * np.linspace(0.0, 1.0, fade_samples, endpoint=False)))
    seg[:fade_samples]  *= fade
    seg[-fade_samples:] *= fade[::-1]
    return seg


def _generate_wav(model_name, csv_path, wav_path):
    df = pd.read_csv(csv_path)
    fs = int(df["sampling_rate"].iloc[0])

    segment_samples = int(SEGMENT_S * fs)
    silence_samples = int(SILENCE_S * fs)
    fade_samples    = int(FADE_S * fs)

    freq_hz = float(df["freq_hz"].iloc[0])
    amps = sorted(df["input_amp"].unique())
    segments = []
    for amp in amps:
        mask = np.isclose(df["input_amp"].values, amp, atol=1e-9)
        signal = df.loc[mask, "output_v"].to_numpy(dtype=np.float64)
        seg = _make_segment(signal, segment_samples, fade_samples)

        h1 = _measure_h1(signal, fs, freq_hz)
        if h1 > 0:
            seg *= TARGET_H1 / h1
        segments.append(seg)

    silence = np.zeros(silence_samples)
    parts = []
    for i, seg in enumerate(segments):
        if i > 0:
            parts.append(silence)
        parts.append(seg)
    audio = np.concatenate(parts)

    audio = np.clip(audio, -1.0, 1.0)
    audio_int16 = (audio * 32767).astype(np.int16)
    scipy.io.wavfile.write(str(wav_path), fs, audio_int16)
    print(f"wrote: {wav_path}")


# ── Public entry point ────────────────────────────────────────────────────────

def generate(model_name, build_dir, root_dir, force=False):
    csv_path = _csv_path(model_name, build_dir)
    wav_path = _wav_path(model_name, build_dir)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    if not csv_path.exists() or force:
        _generate_csv(model_name, csv_path, root_dir)

    if not wav_path.exists() or force:
        _generate_wav(model_name, csv_path, wav_path)
    else:
        print(f"skip (exists): {wav_path}")
