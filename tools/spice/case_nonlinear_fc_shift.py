from pathlib import Path

import numpy as np


VT = 0.026

# Settling / recording parameters (same as old test7)
SETTLE_CYCLES = 30
RECORD_CYCLES = 10
MIN_SETTLE_S = 0.05
MIN_RECORD_S = 0.02

# Amplitude sweep: log-spaced 0.001–0.104 V (normalized 0.02–2 × 2VT), 40 points
DEFAULT_AMPS = np.geomspace(0.001, 0.104, 40).tolist()


def _generate_freqs(fc_hz):
    """Log-spaced frequency sweep covering fc*0.15 to fc*2.5 (60 points).

    Log-spacing gives uniform resolution on the log axis regardless of where
    the resonance peak falls. The lower bound fc*0.15 covers peak shifts down
    to ~0.25*fc at maximum amplitude, while avoiding very-low-frequency
    simulations that require long settle times.
    """
    return np.logspace(
        np.log10(fc_hz * 0.15),
        np.log10(fc_hz * 2.5),
        60,
    ).tolist()


def add_arguments(parser):
    parser.add_argument("--cutoff-hz", type=float, default=1000.0)
    parser.add_argument("--resonance-k", type=float, default=2.0)
    parser.add_argument("--sampling-rate", type=float, default=48000.0)


def get_csv_fieldnames():
    return ["freq_hz", "input_amp", "gain_db"]


def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "out" / "nonlinear_fc_shift" / "spice.csv"


def build_jobs(args, root_dir, build_dir):
    circuit_file = root_dir / "models" / "spice" / "case_nonlinear_fc_shift.cir"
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

            jobs.append(
                {
                    "job_name": job_name,
                    "circuit_file": circuit_file,
                    "generated_circuit_file": generated_circuit_file,
                    "wrdata_file": wrdata_file,
                    "circuit_params": {
                        "sampling_rate": f"{args.sampling_rate:.12g}",
                        "cutoff_hz": f"{args.cutoff_hz:.12g}",
                        "resonance_k": f"{args.resonance_k:.12g}",
                        "input_amp": f"{amp:.12g}",
                        "freq_hz": f"{freq_hz:.12g}",
                        "settle_time": f"{settle_time:.12g}",
                        "record_time": f"{record_time:.12g}",
                    },
                    "control_params": {
                        "out_path": wrdata_file.as_posix(),
                    },
                    "meta": {
                        "cutoff_hz": args.cutoff_hz,
                        "resonance_k": args.resonance_k,
                        "input_amp": amp,
                        "freq_hz": freq_hz,
                        "settle_time": settle_time,
                        "sampling_rate": args.sampling_rate,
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

    time_s = raw[:, 0]
    out_v = raw[:, 1]

    # Extract steady-state record region (after settling)
    settle_time = job["meta"]["settle_time"]
    settle_idx = int(np.searchsorted(time_s, settle_time))
    recorded = out_v[settle_idx:]

    if len(recorded) < 4:
        return []

    amplitude_out = (np.max(recorded) - np.min(recorded)) / 2.0
    input_amp = job["meta"]["input_amp"]

    if amplitude_out > 0.0:
        gain_db = 20.0 * np.log10(amplitude_out / input_amp)
    else:
        gain_db = float("nan")

    return [
        {
            "freq_hz": job["meta"]["freq_hz"],
            "input_amp": input_amp,
            "gain_db": gain_db,
        }
    ]
