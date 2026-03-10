from pathlib import Path

import numpy as np


def add_arguments(parser):
    parser.add_argument("--cutoff-hz", type=float, default=1000.0)
    parser.add_argument("--resonance-k", type=float, default=4.3)
    parser.add_argument("--input-amp", type=float, default=1.0)
    parser.add_argument("--input-freq", type=float, default=1570.8)
    parser.add_argument("--input-duration", type=float, default=1.0)
    parser.add_argument("--observe-duration", type=float, default=1.0)
    parser.add_argument("--sampling-rate", type=float, default=48000.0*2)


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
    return build_dir / "out" / "self_oscillation_sustain" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    circuit_file = root_dir / "models" / "spice" / "input_gated_sine.cir"
    total_duration = args.input_duration + args.observe_duration
    num_samples = round(total_duration * args.sampling_rate)

    job_name = (
        f"fc_{args.cutoff_hz:.6g}"
        f"_k_{args.resonance_k:.6g}"
        f"_f_{args.input_freq:.6g}"
    )
    generated_circuit_file = build_dir / "tmp" / "spice" / f"{job_name}.generated.cir"
    wrdata_file = build_dir / "tmp" / "spice" / f"{job_name}.wrdata.txt"

    return [
        {
            "job_name": job_name,
            "circuit_file": circuit_file,
            "generated_circuit_file": generated_circuit_file,
            "wrdata_file": wrdata_file,
            "circuit_params": {
                "sampling_rate":    f"{args.sampling_rate:.12g}",
                "cutoff_hz":        f"{args.cutoff_hz:.12g}",
                "resonance_k":      f"{args.resonance_k:.12g}",
                "input_amp":        f"{args.input_amp:.12g}",
                "input_freq":       f"{args.input_freq:.12g}",
                "input_duration":   f"{args.input_duration:.12g}",
                "observe_duration": f"{args.observe_duration:.12g}",
            },
            "control_params": {
                "out_path": wrdata_file.as_posix(),
            },
            "meta": {
                "cutoff_hz":        args.cutoff_hz,
                "resonance_k":      args.resonance_k,
                "input_amp":        args.input_amp,
                "sampling_rate":    args.sampling_rate,
                "num_samples":      num_samples,
                "input_duration":   args.input_duration,
            },
        }
    ]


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

    time_s    = raw[:, 0]
    base_in_v = raw[:, 1]  # direct signal (not step response)
    out_v     = raw[:, 2]  # direct signal (not step response)

    num_samples = job["meta"]["num_samples"]

    if len(time_s) < num_samples:
        pad_count = num_samples - len(time_s)

        if len(time_s) >= 2:
            dt = time_s[1] - time_s[0]
        else:
            dt = 1.0 / float(job["meta"]["sampling_rate"])

        extra_time = time_s[-1] + dt * np.arange(1, pad_count + 1)
        time_s    = np.concatenate([time_s, extra_time])
        base_in_v = np.pad(base_in_v, (0, pad_count))
        out_v     = np.pad(out_v,     (0, pad_count))
    else:
        time_s    = time_s[:num_samples]
        base_in_v = base_in_v[:num_samples]
        out_v     = out_v[:num_samples]

    rows = []
    for i in range(num_samples):
        rows.append(
            {
                "cutoff_hz":    job["meta"]["cutoff_hz"],
                "resonance_k":  job["meta"]["resonance_k"],
                "input_amp":    job["meta"]["input_amp"],
                "sampling_rate": job["meta"]["sampling_rate"],
                "num_samples":  num_samples,
                "time_s":       time_s[i],
                "input_v":      base_in_v[i],
                "output_v":     out_v[i],
            }
        )

    return rows
