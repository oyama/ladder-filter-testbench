import csv
from pathlib import Path

import numpy as np


def add_arguments(parser):
    parser.add_argument("--resonance-k", type=float, default=2.0)
    parser.add_argument("--input-amp", type=float, default=0.01)
    parser.add_argument("--duration", type=float, default=2.7)
    parser.add_argument("--cutoff-start-hz", type=float, default=27.5)
    parser.add_argument("--cutoff-octave-count", type=int, default=9)
    parser.add_argument("--sampling-rate", type=float, default=48000.0*8)


def get_csv_fieldnames():
    return [
        "cutoff_hz",
        "resonance_k",
        "input_amp",
        "sampling_rate",
        "duration",
        "time_s",
        "input_v",
        "output_v",
    ]


def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "out" / "linear_response_shape" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    circuit_file = root_dir / "models" / "spice" / "case_impulse.cir"

    cutoff_hz_values = [
        args.cutoff_start_hz * (2 ** i) for i in range(args.cutoff_octave_count)
    ]
    jobs = []

    for cutoff_hz in cutoff_hz_values:
        job_name = f"fc_{cutoff_hz:.6g}_k_{args.resonance_k:.6g}"

        generated_circuit_file = build_dir / "tmp" / "spice" / f"{job_name}.generated.cir"
        wrdata_file = build_dir / "tmp" / "spice" / f"{job_name}.wrdata.txt"

        jobs.append(
            {
                "job_name": job_name,
                "circuit_file": circuit_file,
                "generated_circuit_file": generated_circuit_file,
                "wrdata_file": wrdata_file,
                "circuit_params": {
                    "cutoff_hz": f"{cutoff_hz:.12g}",
                    "resonance_k": f"{args.resonance_k:.12g}",
                    "sampling_rate": f"{args.sampling_rate:.12g}",
                    "duration": f"{args.duration}",
                    "input_amp": f"{args.input_amp:.12g}",
                },
                "control_params": {
                    "out_path": wrdata_file.as_posix(),
                },
                "meta": {
                    "cutoff_hz": cutoff_hz,
                    "resonance_k": args.resonance_k,
                    "input_amp": args.input_amp,
                    "sampling_rate": args.sampling_rate,
                    "duration": args.duration,
                },
            }
        )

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

            if len(values) != 3:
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
    base_in_step = raw[:, 1]
    out_step = raw[:, 2]

    base_in_v = np.diff(base_in_step, prepend=0.0)
    # Negate the output: the SPICE circuit's E_out polarity cannot be flipped
    # because Efb (feedback) references v(out), and reversing E_out would
    # invert the feedback sign, breaking the filter behavior.
    out_v = -np.diff(out_step, prepend=0.0)

    num_samples = int(job["meta"]["duration"]) * int(job["meta"]["sampling_rate"])

    if len(time_s) < num_samples:
        pad_count = num_samples - len(time_s)

        if len(time_s) >= 2:
            dt = time_s[1] - time_s[0]
        else:
            dt = 1.0 / float(job["meta"]["sampling_rate"])

        extra_time = time_s[-1] + dt * np.arange(1, pad_count + 1)
        time_s = np.concatenate([time_s, extra_time])
        base_in_v = np.pad(base_in_v, (0, pad_count))
        out_v = np.pad(out_v, (0, pad_count))
    else:
        time_s = time_s[:num_samples]
        base_in_v = base_in_v[:num_samples]
        out_v = out_v[:num_samples]

    rows = []
    for i in range(num_samples):
        rows.append(
            {
                "cutoff_hz": job["meta"]["cutoff_hz"],
                "resonance_k": job["meta"]["resonance_k"],
                "input_amp": job["meta"]["input_amp"],
                "sampling_rate": job["meta"]["sampling_rate"],
                "duration": job["meta"]["duration"],
                "time_s": time_s[i],
                "input_v": base_in_v[i],
                "output_v": out_v[i],
            }
        )

    return rows
