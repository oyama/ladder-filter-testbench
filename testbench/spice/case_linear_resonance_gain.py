"""SPICE case for linear_resonance_gain.

Reuses the same circuit and measurement as linear_cutoff_accuracy (star-import)
but writes the normalised CSV to a separate results directory so both plot
cases can consume it independently.
"""

from testbench.spice.case_linear_cutoff_accuracy import (
    add_arguments,
    build_jobs,
    get_csv_fieldnames,
    normalize_rows,
)


def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "results" / "linear_resonance_gain" / "spice.csv"
