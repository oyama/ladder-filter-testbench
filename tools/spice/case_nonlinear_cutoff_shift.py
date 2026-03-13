import numpy as np
from tools.spice import (
    DEFAULT_SIM_OVERSAMPLE,
    add_sim_oversample_argument,
    resample_signal,
    uniform_sample_times,
)


VT = 0.026

# Settling / recording parameters
SETTLE_CYCLES = 6
RECORD_CYCLES = 4
MIN_SETTLE_S = 0.03
MIN_RECORD_S = 0.01

# Amplitude sweep: log-spaced 0.001–0.104 V (normalized 0.02–2 × 2VT)
DEFAULT_AMPS = np.geomspace(0.001, 0.104, 30).tolist()


def _generate_freqs(fc_hz):
    """Non-uniform log-spaced sweep over fc*0.2 to fc*1.0 (20 points).

    The nonlinear cutoff shift only moves the resonance peak downward from fc,
    so there is no need to sweep above fc or below ~0.2*fc. Use a denser grid
    near fc while preserving coverage down to 0.2*fc for large-signal cases
    where the peak broadens and shifts downward.
    """
    lo = np.logspace(np.log10(fc_hz * 0.2), np.log10(fc_hz * 0.5), 8)
    hi = np.logspace(np.log10(fc_hz * 0.5), np.log10(fc_hz * 1.0), 12)
    return np.unique(np.concatenate([lo, hi])).tolist()


def add_arguments(parser):
    parser.add_argument("--cutoff-hz", type=float, default=1000.0)
    parser.add_argument("--resonance-k", type=float, default=2.0)
    parser.add_argument("--sampling-rate", type=float, default=48000.0)
    add_sim_oversample_argument(parser, default=DEFAULT_SIM_OVERSAMPLE)


def get_csv_fieldnames():
    return ["cutoff_hz", "resonance_k", "freq_hz", "input_amp",
            "sampling_rate", "time_s", "output_v"]


def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "results" / "nonlinear_cutoff_shift" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    circuit_file = root_dir / "models" / "spice" / "input_sine.cir"
    freqs = _generate_freqs(args.cutoff_hz)

    jobs = []
    for amp in DEFAULT_AMPS:
        for freq_hz in freqs:
            period = 1.0 / freq_hz
            settle_time = max(MIN_SETTLE_S, SETTLE_CYCLES * period)
            record_time = max(MIN_RECORD_S, RECORD_CYCLES * period)

            job_name = (
                f"ssfc_fc{args.cutoff_hz:.6g}"
                f"_k{args.resonance_k:.6g}"
                f"_f{freq_hz:.6g}"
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
                    "sim_oversample": f"{args.sim_oversample:d}",
                    "cutoff_hz":     f"{args.cutoff_hz:.12g}",
                    "resonance_k":   f"{args.resonance_k:.12g}",
                    "input_amp":     f"{amp:.12g}",
                    "freq_hz":       f"{freq_hz:.12g}",
                    "settle_time":   f"{settle_time:.12g}",
                    "record_time":   f"{record_time:.12g}",
                },
                "control_params": {
                    "out_path": wrdata_file.as_posix(),
                },
                "meta": {
                    "cutoff_hz":     args.cutoff_hz,
                    "resonance_k":   args.resonance_k,
                    "input_amp":     amp,
                    "freq_hz":       freq_hz,
                    "settle_time":   settle_time,
                    "sampling_rate": args.sampling_rate,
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

    time_raw = raw[:, 0]
    out_raw  = raw[:, 1]

    meta        = job["meta"]
    settle_time = meta["settle_time"]

    record_time = float(np.max(time_raw) - settle_time)
    num_samples = max(1, int(round(record_time * meta["sampling_rate"])))
    time_s = uniform_sample_times(num_samples, meta["sampling_rate"], start_time=settle_time)
    out_v = resample_signal(time_raw, out_raw, time_s)

    if len(out_v) < 4:
        return []

    return [
        {
            "cutoff_hz":     meta["cutoff_hz"],
            "resonance_k":   meta["resonance_k"],
            "freq_hz":       meta["freq_hz"],
            "input_amp":     meta["input_amp"],
            "sampling_rate": meta["sampling_rate"],
            "time_s":        float(time_s[i]),
            "output_v":      float(out_v[i]),
        }
        for i in range(num_samples)
    ]
