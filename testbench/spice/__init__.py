import numpy as np


DEFAULT_SIM_OVERSAMPLE = 8


def add_sim_oversample_argument(parser, default=DEFAULT_SIM_OVERSAMPLE):
    parser.add_argument("--sim-oversample", type=int, default=default)


def uniform_sample_times(num_samples, sampling_rate, start_time=0.0):
    dt = 1.0 / float(sampling_rate)
    return start_time + np.arange(int(num_samples), dtype=float) * dt


def resample_signal(time_raw, value_raw, target_times):
    if len(time_raw) == 0:
        raise ValueError("No transient samples found")
    return np.interp(
        target_times,
        time_raw,
        value_raw,
        left=value_raw[0],
        right=value_raw[-1],
    )


def read_wrdata_rows(wrdata_file, expected_columns):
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
            if len(values) != expected_columns:
                raise ValueError(
                    f"Unexpected wrdata row format in {wrdata_file}: {line.rstrip()}"
                )
            rows.append(values)

    if not rows:
        raise ValueError(f"No numeric rows found in {wrdata_file}")

    return np.asarray(rows, dtype=float)
