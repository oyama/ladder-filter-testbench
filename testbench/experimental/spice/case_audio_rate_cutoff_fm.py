# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
from testbench.spice import (
    DEFAULT_SIM_OVERSAMPLE,
    add_sim_oversample_argument,
    read_wrdata_rows,
    resample_signal,
    uniform_sample_times,
)


def add_arguments(parser):
    parser.add_argument("--sampling-rate", type=float, default=96000.0)
    parser.add_argument("--resonance-k", type=float, default=4.0)
    parser.add_argument("--input-amp", type=float, default=1.0)
    parser.add_argument("--input-freq", type=float, default=440.0)
    parser.add_argument("--cutoff-min", type=float, default=20.0)
    parser.add_argument("--cutoff-max", type=float, default=10000.0)
    parser.add_argument("--cutoff-mod-freq", type=float, default=440.0 / 3.0)
    parser.add_argument("--settle-time", type=float, default=0.05)
    parser.add_argument("--record-time", type=float, default=0.05)
    add_sim_oversample_argument(parser, default=DEFAULT_SIM_OVERSAMPLE)


def get_csv_fieldnames():
    return [
        "cutoff_hz",
        "resonance_k",
        "freq_hz",
        "input_amp",
        "cutoff_mod_freq_hz",
        "sampling_rate",
        "time_s",
        "input_v",
        "output_v",
    ]


def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "results" / "audio_rate_cutoff_fm" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    circuit_file = root_dir / "models" / "spice" / "input_sine_fc_fm.cir"
    job_name = (
        f"arcfm_fc{args.cutoff_min:.6g}_{args.cutoff_max:.6g}"
        f"_fm{args.cutoff_mod_freq:.6g}_fin{args.input_freq:.6g}"
        f"_k{args.resonance_k:.6g}"
    )
    generated_circuit_file = build_dir / "tmp" / "spice" / f"{job_name}.generated.cir"
    wrdata_file = build_dir / "tmp" / "spice" / f"{job_name}.wrdata.txt"
    record_samples = int(round(args.record_time * args.sampling_rate))

    return [
        {
            "job_name": job_name,
            "circuit_file": circuit_file,
            "generated_circuit_file": generated_circuit_file,
            "wrdata_file": wrdata_file,
            "circuit_params": {
                "sampling_rate": f"{args.sampling_rate:.12g}",
                "sim_oversample": f"{args.sim_oversample:d}",
                "resonance_k": f"{args.resonance_k:.12g}",
                "input_amp": f"{args.input_amp:.12g}",
                "input_freq": f"{args.input_freq:.12g}",
                "cutoff_min_hz": f"{args.cutoff_min:.12g}",
                "cutoff_max_hz": f"{args.cutoff_max:.12g}",
                "cutoff_mod_hz": f"{args.cutoff_mod_freq:.12g}",
                "settle_time": f"{args.settle_time:.12g}",
                "record_time": f"{args.record_time:.12g}",
            },
            "control_params": {
                "out_path": wrdata_file.as_posix(),
            },
            "meta": {
                "cutoff_min_hz": args.cutoff_min,
                "cutoff_max_hz": args.cutoff_max,
                "resonance_k": args.resonance_k,
                "input_freq": args.input_freq,
                "input_amp": args.input_amp,
                "cutoff_mod_freq_hz": args.cutoff_mod_freq,
                "sampling_rate": args.sampling_rate,
                "settle_time": args.settle_time,
                "record_samples": record_samples,
            },
        }
    ]


def normalize_rows(job):
    raw = read_wrdata_rows(job["wrdata_file"], expected_columns=4)
    time_raw = raw[:, 0]
    input_raw = raw[:, 1]
    cutoff_raw = raw[:, 2]
    out_raw = raw[:, 3]

    meta = job["meta"]
    record_samples = meta["record_samples"]
    time_s = uniform_sample_times(record_samples, meta["sampling_rate"], start_time=meta["settle_time"])
    input_v = resample_signal(time_raw, input_raw, time_s)
    cutoff_hz = resample_signal(time_raw, cutoff_raw, time_s)
    output_v = resample_signal(time_raw, out_raw, time_s)

    if len(output_v) < 4:
        return []

    dt = 1.0 / meta["sampling_rate"]
    return [
        {
            "cutoff_hz": float(cutoff_hz[i]),
            "resonance_k": meta["resonance_k"],
            "freq_hz": meta["input_freq"],
            "input_amp": meta["input_amp"],
            "cutoff_mod_freq_hz": meta["cutoff_mod_freq_hz"],
            "sampling_rate": meta["sampling_rate"],
            "time_s": float(i * dt),
            "input_v": float(input_v[i]),
            "output_v": float(output_v[i]),
        }
        for i in range(record_samples)
    ]
