import math
from pathlib import Path

import numpy as np


FS         = 48000.0        # 48 kHz — matches D'Angelo (2014)
DURATION   = 1.0
F_START    = 10.0
F_END      = 20000.0
INPUT_AMP  = 0.01
SIM_OVERSAMPLE = 8

# 88-key grand piano range: A0..A8 in 1-octave steps
CUTOFF_HZ_LIST = [27.5, 55.0, 110.0, 220.0, 440.0, 880.0, 1760.0, 3520.0, 7040.0]


def _compute_L(duration, f_start, f_end):
    return duration / math.log(f_end / f_start)


def add_arguments(parser):
    parser.add_argument("--resonance-k",  type=float, default=2.0)
    parser.add_argument("--input-amp",    type=float, default=INPUT_AMP)
    parser.add_argument("--duration",     type=float, default=DURATION)
    parser.add_argument("--sampling-rate",type=float, default=FS)
    parser.add_argument("--sim-oversample", type=int, default=SIM_OVERSAMPLE)
    parser.add_argument("--f-start",      type=float, default=F_START)
    parser.add_argument("--f-end",        type=float, default=F_END)


def get_csv_fieldnames():
    return [
        "cutoff_hz", "resonance_k", "input_amp", "sampling_rate",
        "num_samples", "time_s", "input_v", "output_v",
    ]


def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "results" / "linear_frequency_response" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    circuit_file = root_dir / "models" / "spice" / "input_ess.cir"
    num_samples  = int(args.sampling_rate * args.duration)
    L_val        = _compute_L(args.duration, args.f_start, args.f_end)

    cutoff_hz_values = CUTOFF_HZ_LIST

    jobs = []
    for cutoff_hz in cutoff_hz_values:
        job_name = f"ess_fc{cutoff_hz:.6g}_k{args.resonance_k:.6g}"
        generated_circuit_file = build_dir / "tmp" / "spice" / f"{job_name}.generated.cir"
        wrdata_file             = build_dir / "tmp" / "spice" / f"{job_name}.wrdata.txt"

        jobs.append({
            "job_name":                job_name,
            "circuit_file":            circuit_file,
            "generated_circuit_file":  generated_circuit_file,
            "wrdata_file":             wrdata_file,
            "circuit_params": {
                "sampling_rate": f"{args.sampling_rate:.12g}",
                "sim_oversample": f"{args.sim_oversample:d}",
                "cutoff_hz":     f"{cutoff_hz:.12g}",
                "resonance_k":   f"{args.resonance_k:.12g}",
                "input_amp":     f"{args.input_amp:.12g}",
                "duration":      f"{args.duration:.12g}",
                "f_start":       f"{args.f_start:.12g}",
                "L_val":         f"{L_val:.12g}",
            },
            "control_params": {
                "out_path": wrdata_file.as_posix(),
            },
            "meta": {
                "cutoff_hz":     cutoff_hz,
                "resonance_k":   args.resonance_k,
                "input_amp":     args.input_amp,
                "sampling_rate": args.sampling_rate,
                "num_samples":   num_samples,
                "duration":      args.duration,
                "f_start":       args.f_start,
                "f_end":         args.f_end,
                "L_val":         L_val,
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
    raw  = read_wrdata_rows(job["wrdata_file"])
    time_raw = raw[:, 0]
    out_raw  = raw[:, 1]

    num_samples = job["meta"]["num_samples"]
    sampling_rate = job["meta"]["sampling_rate"]
    dt = 1.0 / sampling_rate
    time_s = np.arange(num_samples, dtype=float) * dt
    out_v = np.interp(time_s, time_raw, out_raw, left=out_raw[0], right=out_raw[-1])

    if len(time_raw) == 0:
        raise ValueError(f"No transient samples found in {job['wrdata_file']}")

    # Reconstruct ESS input analytically (same formula as B-source in circuit).
    L_val    = job["meta"]["L_val"]
    f_start  = job["meta"]["f_start"]
    input_amp = job["meta"]["input_amp"]
    input_v  = input_amp * np.sin(
        2 * np.pi * f_start * L_val * (np.exp(time_s / L_val) - 1)
    )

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
