# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
import math

from testbench.spice import (
    spice_tmp_dir,
    add_sim_oversample_argument,
    read_wrdata_rows,
    resample_signal,
    uniform_sample_times,
)


FS = 48000.0 * 8  # 384 kHz
DURATION = 2.0
F_START = 20.0
F_END = 100000.0
INPUT_AMP = 0.1
SIM_OVERSAMPLE = 1


def _compute_L(duration, f_start, f_end):
    return duration / math.log(f_end / f_start)


def add_arguments(parser):
    parser.add_argument("--cutoff", type=float, default=1000.0)
    parser.add_argument("--resonance-k", type=float, default=4.0)
    parser.add_argument("--input-amp", type=float, default=INPUT_AMP)
    parser.add_argument("--sampling-rate", type=float, default=FS)
    parser.add_argument("--duration", type=float, default=DURATION)
    parser.add_argument("--f-start", type=float, default=F_START)
    parser.add_argument("--f-end", type=float, default=F_END)
    add_sim_oversample_argument(parser, default=SIM_OVERSAMPLE)


def get_csv_fieldnames():
    return [
        "cutoff_hz",
        "resonance_k",
        "input_amp",
        "sampling_rate",
        "num_samples",
        "duration_s",
        "f_start_hz",
        "f_end_hz",
        "time_s",
        "output_v",
    ]


def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "results" / "nonlinear_harmonic_spectra" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    circuit_file = root_dir / "models" / "spice" / "input_ess.cir"
    num_samples = int(args.sampling_rate * args.duration)
    # Match the C++ case: cap the ESS end frequency at 0.45 * fs (90 % of Nyquist).
    f_end = min(args.f_end, args.sampling_rate * 0.45)
    if not f_end > args.f_start:
        # Same rule as the C++ case; ln(f_end/f_start) would be zero or negative.
        raise SystemExit(
            f"error: sweep end frequency ({f_end:g} Hz after the 0.45*fs cap) "
            f"must be above --f-start ({args.f_start:g} Hz)"
        )
    L_val = _compute_L(args.duration, args.f_start, f_end)

    job_name = f"hs_fc{args.cutoff:.6g}_k{args.resonance_k:.6g}_a{args.input_amp:.6g}"
    generated_circuit_file = spice_tmp_dir(build_dir) / f"{job_name}.generated.cir"
    wrdata_file = spice_tmp_dir(build_dir) / f"{job_name}.wrdata.txt"

    return [
        {
            "job_name": job_name,
            "circuit_file": circuit_file,
            "generated_circuit_file": generated_circuit_file,
            "wrdata_file": wrdata_file,
            "circuit_params": {
                "sampling_rate": f"{args.sampling_rate:.12g}",
                "sim_oversample": f"{args.sim_oversample:d}",
                "cutoff_hz": f"{args.cutoff:.12g}",
                "resonance_k": f"{args.resonance_k:.12g}",
                "input_amp": f"{args.input_amp:.12g}",
                "duration": f"{args.duration:.12g}",
                "f_start": f"{args.f_start:.12g}",
                "L_val": f"{L_val:.12g}",
            },
            "control_params": {
                "out_path": wrdata_file.as_posix(),
            },
            "meta": {
                "cutoff_hz": args.cutoff,
                "resonance_k": args.resonance_k,
                "input_amp": args.input_amp,
                "sampling_rate": args.sampling_rate,
                "num_samples": num_samples,
                "duration": args.duration,
                "f_start": args.f_start,
                "f_end": f_end,
                "L_val": L_val,
            },
        }
    ]


def normalize_rows(job):
    raw = read_wrdata_rows(job["wrdata_file"], expected_columns=2)

    time_raw = raw[:, 0]
    out_raw = raw[:, 1]

    num_samples = job["meta"]["num_samples"]
    time_s = uniform_sample_times(num_samples, job["meta"]["sampling_rate"])
    out_v = resample_signal(time_raw, out_raw, time_s)

    rows = []
    for i in range(num_samples):
        rows.append(
            {
                "cutoff_hz": job["meta"]["cutoff_hz"],
                "resonance_k": job["meta"]["resonance_k"],
                "input_amp": job["meta"]["input_amp"],
                "sampling_rate": job["meta"]["sampling_rate"],
                "num_samples": num_samples,
                "duration_s": job["meta"]["duration"],
                "f_start_hz": job["meta"]["f_start"],
                "f_end_hz": job["meta"]["f_end"],
                "time_s": time_s[i],
                "output_v": out_v[i],
            }
        )

    return rows
