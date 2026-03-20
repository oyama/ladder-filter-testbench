from pathlib import Path

import numpy as np
from testbench.spice import read_wrdata_rows


FS         = 48000.0        # 48 kHz — matches D'Angelo (2014)
DURATION   = 0.682666667
INPUT_AMP  = 0.01
SIM_OVERSAMPLE = 8

# 88-key grand piano range: A0..A8 in 1-octave steps
CUTOFF_HZ_LIST = [27.5, 55.0, 110.0, 220.0, 440.0, 880.0, 1760.0, 3520.0, 7040.0]


def add_arguments(parser):
    parser.add_argument("--resonance-k",  type=float, default=2.0)
    parser.add_argument("--input-amp",    type=float, default=INPUT_AMP)
    parser.add_argument("--duration",     type=float, default=DURATION)
    parser.add_argument("--sampling-rate",type=float, default=FS)
    parser.add_argument("--sim-oversample", type=int, default=SIM_OVERSAMPLE)


def get_csv_fieldnames():
    return [
        "cutoff_hz", "resonance_k", "input_amp", "sampling_rate",
        "num_samples", "time_s", "input_v", "output_v",
    ]


def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "results" / "linear_frequency_response" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    circuit_file = root_dir / "models" / "spice" / "input_impulse.cir"
    num_samples  = int(args.sampling_rate * args.duration)

    cutoff_hz_values = CUTOFF_HZ_LIST

    jobs = []
    for cutoff_hz in cutoff_hz_values:
        job_name = f"impulse_fc{cutoff_hz:.6g}_k{args.resonance_k:.6g}"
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
            },
        })

    return jobs


def normalize_rows(job):
    raw  = read_wrdata_rows(job["wrdata_file"], expected_columns=2)
    time_raw = raw[:, 0]
    out_raw  = raw[:, 1]

    num_samples = job["meta"]["num_samples"]
    sampling_rate = job["meta"]["sampling_rate"]
    dt = 1.0 / sampling_rate
    time_s = np.arange(num_samples, dtype=float) * dt
    out_v = np.interp(time_s, time_raw, out_raw, left=out_raw[0], right=out_raw[-1])

    if len(time_raw) == 0:
        raise ValueError(f"No transient samples found in {job['wrdata_file']}")

    input_amp = job["meta"]["input_amp"]
    input_v = np.zeros_like(time_s)
    if len(input_v) > 0:
        input_v[0] = input_amp

    output_step = np.interp(time_s, time_raw, out_raw, left=out_raw[0], right=out_raw[-1])
    out_v = np.zeros_like(output_step)
    if len(output_step) > 0:
        out_v[0] = output_step[0]
        out_v[1:] = np.diff(output_step)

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
