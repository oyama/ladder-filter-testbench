# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
from testbench.experimental.spice import case_audio_rate_cutoff_fm as base_case

add_arguments = base_case.add_arguments
get_csv_fieldnames = base_case.get_csv_fieldnames
normalize_rows = base_case.normalize_rows

def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "results" / "audio_rate_cutoff_fm_pulse" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    circuit_file = root_dir / "models" / "spice" / "input_pulse_fc_fm.cir"
    job_name = (
        f"arcfmpulse_fc{args.cutoff_min:.6g}_{args.cutoff_max:.6g}"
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
            "control_params": {"out_path": wrdata_file.as_posix()},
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
