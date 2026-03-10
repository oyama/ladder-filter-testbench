import math
from pathlib import Path

import numpy as np


FS          = 48000.0 * 8   # 384 kHz
NUM_SAMPLES = 262144        # 2^18 — FFT-friendly impulse response length
INPUT_AMP   = 0.01


def add_arguments(parser):
    parser.add_argument("--resonance-k",        type=float, default=2.0)
    parser.add_argument("--input-amp",           type=float, default=INPUT_AMP)
    parser.add_argument("--cutoff-start-hz",     type=float, default=20.0)
    parser.add_argument("--cutoff-end-hz",       type=float, default=20000.0)
    parser.add_argument("--steps-per-octave",    type=int,   default=1)
    parser.add_argument("--sampling-rate",       type=float, default=FS)


def get_csv_fieldnames():
    return [
        "cutoff_hz",
        "resonance_k",
        "input_amp",
        "sampling_rate",
        "num_samples",
        "time_s",
        "input_v",
        "output_v",
    ]


def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "out" / "linear_resonance_peak" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    circuit_file = root_dir / "models" / "spice" / "input_impulse.cir"
    duration     = NUM_SAMPLES / args.sampling_rate

    log_start = math.log2(args.cutoff_start_hz)
    log_end   = math.log2(args.cutoff_end_hz)
    n_steps   = round((log_end - log_start) * args.steps_per_octave)
    cutoff_hz_values = [
        args.cutoff_start_hz * 2 ** (i / args.steps_per_octave)
        for i in range(n_steps + 1)
    ]

    jobs = []
    for cutoff_hz in cutoff_hz_values:
        job_name = f"imp_rp_fc{cutoff_hz:.6g}_k{args.resonance_k:.6g}"

        generated_circuit_file = build_dir / "tmp" / "spice" / f"{job_name}.generated.cir"
        wrdata_file             = build_dir / "tmp" / "spice" / f"{job_name}.wrdata.txt"

        jobs.append({
            "job_name":               job_name,
            "circuit_file":           circuit_file,
            "generated_circuit_file": generated_circuit_file,
            "wrdata_file":            wrdata_file,
            "circuit_params": {
                "sampling_rate": f"{args.sampling_rate:.12g}",
                "cutoff_hz":     f"{cutoff_hz:.12g}",
                "resonance_k":   f"{args.resonance_k:.12g}",
                "input_amp":     f"{args.input_amp:.12g}",
                "duration":      f"{duration:.12g}",
            },
            "control_params": {
                "out_path": wrdata_file.as_posix(),
            },
            "meta": {
                "cutoff_hz":     cutoff_hz,
                "resonance_k":   args.resonance_k,
                "input_amp":     args.input_amp,
                "sampling_rate": args.sampling_rate,
                "num_samples":   NUM_SAMPLES,
            },
        })

    return jobs


def read_wrdata_rows(wrdata_file):
    rows = []
    with wrdata_file.open("r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if not stripped:
                continue
            parts = [x.rstrip("_") for x in stripped.split()]
            try:
                values = [float(x) for x in parts]
            except ValueError:
                continue
            if len(values) != 2:
                raise ValueError(
                    f"Unexpected wrdata row format in {wrdata_file}: {line.rstrip()}"
                )
            rows.append(values)

    if not rows:
        raise ValueError(f"No numeric rows found in {wrdata_file}")

    return np.asarray(rows, dtype=float)


def normalize_rows(job):
    raw = read_wrdata_rows(job["wrdata_file"])

    time_s = raw[:, 0]
    out_v  = raw[:, 1]

    num_samples = job["meta"]["num_samples"]
    input_amp   = job["meta"]["input_amp"]

    if len(time_s) < num_samples:
        pad_count  = num_samples - len(time_s)
        dt         = time_s[1] - time_s[0] if len(time_s) >= 2 \
                     else 1.0 / job["meta"]["sampling_rate"]
        extra_time = time_s[-1] + dt * np.arange(1, pad_count + 1)
        time_s     = np.concatenate([time_s, extra_time])
        out_v      = np.pad(out_v, (0, pad_count))
    else:
        time_s = time_s[:num_samples]
        out_v  = out_v[:num_samples]

    # Step response → impulse response via finite difference.
    # Negate because positive base_in input yields negative v(out) in this circuit.
    out_v = -np.diff(out_v, prepend=0.0)

    # Reconstruct impulse input analytically: amplitude only at sample 0.
    input_v = np.zeros(num_samples)
    input_v[0] = input_amp

    rows = []
    for i in range(num_samples):
        rows.append({
            "cutoff_hz":     job["meta"]["cutoff_hz"],
            "resonance_k":   job["meta"]["resonance_k"],
            "input_amp":     input_amp,
            "sampling_rate": job["meta"]["sampling_rate"],
            "num_samples":   num_samples,
            "time_s":        time_s[i],
            "input_v":       input_v[i],
            "output_v":      out_v[i],
        })

    return rows
