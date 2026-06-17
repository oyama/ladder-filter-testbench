# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
from testbench.spice import (
    spice_tmp_dir,
    DEFAULT_SIM_OVERSAMPLE,
    add_sim_oversample_argument,
    read_wrdata_rows,
    resample_signal,
    uniform_sample_times,
)


def add_arguments(parser):
    parser.add_argument("--cutoff-start", type=float, default=20.0)
    parser.add_argument("--cutoff-end", type=float, default=15000.0)
    parser.add_argument("--resonance-k", type=float, default=3.5)
    parser.add_argument("--input-amp", type=float, default=0.1)
    parser.add_argument("--input-freq", type=float, default=130.81278265)
    parser.add_argument("--sampling-rate", type=float, default=96000.0)
    parser.add_argument("--duration", type=float, default=4.0)
    add_sim_oversample_argument(parser, default=DEFAULT_SIM_OVERSAMPLE)


def get_csv_fieldnames():
    return [
        "cutoff_hz",
        "resonance_k",
        "freq_hz",
        "input_amp",
        "sampling_rate",
        "num_samples",
        "time_s",
        "output_v",
    ]


def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "results" / "nonlinear_cutoff_sweep" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    circuit_file = root_dir / "models" / "spice" / "input_sawtooth_cutoff_sweep.cir"
    job_name = f"ncs_fc{args.cutoff_start:.6g}_{args.cutoff_end:.6g}_k{args.resonance_k:.6g}"
    generated_circuit_file = spice_tmp_dir(build_dir) / f"{job_name}.generated.cir"
    wrdata_file = spice_tmp_dir(build_dir) / f"{job_name}.wrdata.txt"
    record_samples = int(round(args.duration * args.sampling_rate))

    return [
        {
            "job_name": job_name,
            "circuit_file": circuit_file,
            "generated_circuit_file": generated_circuit_file,
            "wrdata_file": wrdata_file,
            "circuit_params": {
                "sampling_rate": f"{args.sampling_rate:.12g}",
                "cutoff_hz": f"{args.cutoff_start:.12g}",
                "cutoff_end_hz": f"{args.cutoff_end:.12g}",
                "resonance_k": f"{args.resonance_k:.12g}",
                "input_amp": f"{args.input_amp:.12g}",
                "input_freq": f"{args.input_freq:.12g}",
                "duration_s": f"{args.duration:.12g}",
                "sim_oversample": f"{args.sim_oversample:d}",
            },
            "control_params": {
                "out_path": wrdata_file.as_posix(),
            },
            "meta": {
                "cutoff_start_hz": args.cutoff_start,
                "cutoff_end_hz": args.cutoff_end,
                "resonance_k": args.resonance_k,
                "input_freq": args.input_freq,
                "input_amp": args.input_amp,
                "sampling_rate": args.sampling_rate,
                "duration_s": args.duration,
                "record_samples": record_samples,
            },
        }
    ]


def normalize_rows(job):
    raw = read_wrdata_rows(job["wrdata_file"], expected_columns=2)
    time_raw = raw[:, 0]
    out_raw = raw[:, 1]

    record_samples = job["meta"]["record_samples"]
    time_s = uniform_sample_times(record_samples, job["meta"]["sampling_rate"])
    out_v = resample_signal(time_raw - time_raw[0], out_raw, time_s)

    start = job["meta"]["cutoff_start_hz"]
    end = job["meta"]["cutoff_end_hz"]
    duration = job["meta"]["duration_s"]
    ratio = end / start

    rows = []
    for i, t in enumerate(time_s):
        cutoff_hz = start * ratio ** min(max(t / duration, 0.0), 1.0)
        rows.append(
            {
                "cutoff_hz": cutoff_hz,
                "resonance_k": job["meta"]["resonance_k"],
                "freq_hz": job["meta"]["input_freq"],
                "input_amp": job["meta"]["input_amp"],
                "sampling_rate": job["meta"]["sampling_rate"],
                "num_samples": record_samples,
                "time_s": t,
                "output_v": out_v[i],
            }
        )
    return rows
