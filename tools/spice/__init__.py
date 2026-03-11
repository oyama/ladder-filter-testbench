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
