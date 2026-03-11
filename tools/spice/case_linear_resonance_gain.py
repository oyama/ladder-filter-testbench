from .case_linear_resonance_peak import *  # noqa: F401,F403


def get_normalized_csv_path(args, root_dir, build_dir):
    return build_dir / "results" / "linear_resonance_gain" / "spice.csv"
