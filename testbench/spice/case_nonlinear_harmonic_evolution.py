import numpy as np
from testbench.spice import (
    DEFAULT_SIM_OVERSAMPLE,
    add_sim_oversample_argument,
    read_input_signal_csv,
    read_wrdata_rows,
    resample_signal,
    uniform_sample_times,
)


INPUT_FREQ       = 65.41   # C2
SETTLE_CYCLES    = 20
RECORD_CYCLES    = 10
MIN_SETTLE_S     = 0.10
MIN_RECORD_S     = 0.05
DEFAULT_RESONANCE_KS = [0.0]
DEFAULT_AMPS     = np.linspace(0.001, 0.390, 40).tolist()
DEFAULT_N_AMPS   = 40


def add_arguments(parser):
    parser.add_argument("--cutoff-hz",      type=float, default=1000.0)
    parser.add_argument("--sampling-rate",  type=float, default=48000.0)
    parser.add_argument("--input-freq",     type=float, default=INPUT_FREQ)
    parser.add_argument("--resonance-k",    type=float, default=None)
    parser.add_argument("--n-amps",         type=int,   default=DEFAULT_N_AMPS,
                        help="number of amplitude steps (default: 40)")
    parser.add_argument("--record-cycles",  type=int,   default=RECORD_CYCLES,
                        help="number of cycles to record per job (default: 10)")
    parser.add_argument("--input-csv",      type=str,   default=None,
                        help="shared external input CSV with time_s,input_v columns")
    parser.add_argument("--input-amp",      type=float, default=None,
                        help="override input_amp metadata when using --input-csv")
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
    return build_dir / "results" / "nonlinear_harmonic_evolution" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    if args.input_csv is None and args.n_amps < 2:
        raise ValueError("--n-amps must be >= 2")

    use_external_input = args.input_csv is not None
    if use_external_input:
        circuit_file = root_dir / "models" / "spice" / "input_external_pwl.cir"
        input_rows = read_input_signal_csv(args.input_csv)
        target_times = input_rows[:, 0]
        input_values = input_rows[:, 1]
        if len(target_times) < 2:
            raise ValueError("--input-csv must contain at least two rows")
        record_samples = len(target_times)
        total_time = float(target_times[-1] + (target_times[1] - target_times[0]))
        settle_time = 0.0
        record_time = total_time
    else:
        circuit_file = root_dir / "models" / "spice" / "input_sawtooth.cir"
        period = 1.0 / args.input_freq
        settle_time  = max(MIN_SETTLE_S, SETTLE_CYCLES * period)
        record_time  = max(MIN_RECORD_S, args.record_cycles * period)
        record_samples = int(round(record_time * args.sampling_rate))

    resonance_ks = (
        [args.resonance_k]
        if args.resonance_k is not None
        else DEFAULT_RESONANCE_KS
    )

    amps = (
        [float(args.input_amp if args.input_amp is not None else np.max(np.abs(input_values)))]
        if use_external_input
        else np.linspace(0.001, 0.390, args.n_amps).tolist()
    )

    jobs = []
    for k in resonance_ks:
        for amp in amps:
            job_name = (
                f"hvl_fc{args.cutoff_hz:.6g}"
                f"_k{k:.6g}"
                f"_a{amp:.6g}"
            )
            generated_circuit_file = build_dir / "tmp" / "spice" / f"{job_name}.generated.cir"
            wrdata_file = build_dir / "tmp" / "spice" / f"{job_name}.wrdata.txt"
            pwl_include_file = build_dir / "tmp" / "spice" / "input_pwl.inc"

            if use_external_input:
                lines = ["* generated PWL input", "Vin in_src 0 PWL("]
                for time_s, input_v in input_rows:
                    lines.append(f"+ {time_s:.12g} {input_v:.12g}")
                lines.append("+ )")
                pwl_include_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

            job = {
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
                    "sim_oversample": f"{args.sim_oversample:d}",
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
            }
            if use_external_input:
                job["meta"]["input_csv"] = args.input_csv
            jobs.append(job)

    return jobs


def normalize_rows(job):
    raw = read_wrdata_rows(job["wrdata_file"], expected_columns=2)

    time_raw = raw[:, 0]
    out_raw  = raw[:, 1]

    record_samples = job["meta"]["record_samples"]
    if "input_csv" in job["meta"]:
        input_rows = read_input_signal_csv(job["meta"]["input_csv"])
        time_s = input_rows[:, 0]
    else:
        time_s = uniform_sample_times(record_samples, job["meta"]["sampling_rate"])
    out_v = resample_signal(time_raw - time_raw[0], out_raw, time_s)

    rows = []
    for i in range(len(time_s)):
        rows.append({
            "cutoff_hz":     job["meta"]["cutoff_hz"],
            "resonance_k":   job["meta"]["resonance_k"],
            "freq_hz":       job["meta"]["input_freq"],
            "input_amp":     job["meta"]["input_amp"],
            "sampling_rate": job["meta"]["sampling_rate"],
            "num_samples":   record_samples,
            "time_s":        time_s[i],
            "output_v":      out_v[i],
        })

    return rows
