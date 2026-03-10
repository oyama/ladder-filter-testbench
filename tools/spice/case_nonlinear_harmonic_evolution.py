from pathlib import Path

import numpy as np


INPUT_FREQ       = 130.8
SETTLE_CYCLES    = 20
RECORD_CYCLES    = 10
MIN_SETTLE_S     = 0.10
MIN_RECORD_S     = 0.05
DEFAULT_RESONANCE_KS = [0.0, 1.0, 2.0, 3.0, 4.0]
DEFAULT_AMPS     = np.linspace(0.001, 0.390, 40).tolist()


def add_arguments(parser):
    parser.add_argument("--cutoff-hz",    type=float, default=1000.0)
    parser.add_argument("--sampling-rate", type=float, default=48000.0)
    parser.add_argument("--input-freq",   type=float, default=INPUT_FREQ)
    parser.add_argument("--resonance-k",  type=float, default=None)


def get_csv_fieldnames():
    return [
        "cutoff_hz",
        "resonance_k",
        "input_freq",
        "input_amp",
        "sampling_rate",
        "num_samples",
        "time_s",
        "output_v",
    ]


def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "out" / "nonlinear_harmonic_evolution" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    circuit_file = root_dir / "models" / "spice" / "input_sawtooth.cir"
    period = 1.0 / args.input_freq
    settle_time  = max(MIN_SETTLE_S, SETTLE_CYCLES * period)
    record_time  = max(MIN_RECORD_S, RECORD_CYCLES * period)
    record_samples = int(round(record_time * args.sampling_rate))

    resonance_ks = (
        [args.resonance_k]
        if args.resonance_k is not None
        else DEFAULT_RESONANCE_KS
    )

    jobs = []
    for k in resonance_ks:
        for amp in DEFAULT_AMPS:
            job_name = (
                f"hvl_fc{args.cutoff_hz:.6g}"
                f"_k{k:.6g}"
                f"_a{amp:.6g}"
            )
            generated_circuit_file = build_dir / "tmp" / "spice" / f"{job_name}.generated.cir"
            wrdata_file = build_dir / "tmp" / "spice" / f"{job_name}.wrdata.txt"

            jobs.append({
                "job_name": job_name,
                "circuit_file": circuit_file,
                "generated_circuit_file": generated_circuit_file,
                "wrdata_file": wrdata_file,
                "circuit_params": {
                    "sampling_rate": f"{args.sampling_rate:.12g}",
                    "cutoff_hz":     f"{args.cutoff_hz:.12g}",
                    "resonance_k":   f"{k:.12g}",
                    "input_amp":     f"{amp:.12g}",
                    "input_freq":    f"{args.input_freq:.12g}",
                    "settle_time":   f"{settle_time:.12g}",
                    "record_time":   f"{record_time:.12g}",
                },
                "control_params": {
                    "out_path": wrdata_file.as_posix(),
                },
                "meta": {
                    "cutoff_hz":     args.cutoff_hz,
                    "resonance_k":   k,
                    "input_freq":    args.input_freq,
                    "input_amp":     amp,
                    "sampling_rate": args.sampling_rate,
                    "record_samples": record_samples,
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

    # ngspice tstart shifts output to start at settle_time; normalise to 0.
    time_raw = raw[:, 0]
    out_v    = raw[:, 1]
    time_s   = time_raw - time_raw[0]

    record_samples = job["meta"]["record_samples"]

    if len(time_s) < record_samples:
        pad = record_samples - len(time_s)
        dt  = time_s[1] - time_s[0] if len(time_s) >= 2 else 1.0 / job["meta"]["sampling_rate"]
        time_s = np.concatenate([time_s, time_s[-1] + dt * np.arange(1, pad + 1)])
        out_v  = np.pad(out_v, (0, pad))
    else:
        time_s = time_s[:record_samples]
        out_v  = out_v[:record_samples]

    rows = []
    for i in range(len(time_s)):
        rows.append({
            "cutoff_hz":     job["meta"]["cutoff_hz"],
            "resonance_k":   job["meta"]["resonance_k"],
            "input_freq":    job["meta"]["input_freq"],
            "input_amp":     job["meta"]["input_amp"],
            "sampling_rate": job["meta"]["sampling_rate"],
            "num_samples":   record_samples,
            "time_s":        time_s[i],
            "output_v":      out_v[i],
        })

    return rows
