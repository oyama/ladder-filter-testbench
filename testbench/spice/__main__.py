"""Entry point for running ngspice test cases.

Loads a case module by name, generates parameterised circuit files, runs
ngspice in batch mode, normalises the raw output, and appends the results to
a case CSV file.
"""

import argparse
import csv
import importlib
import re
import shutil
import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BUILD_DIR = ROOT_DIR / "build"
TMP_DIR = BUILD_DIR / "tmp" / "spice"


def find_ngspice():
    exe = shutil.which("ngspice")
    if exe is None:
        raise FileNotFoundError(
            "ngspice was not found in PATH. Please install ngspice and ensure it is available."
        )
    return exe


def ensure_dirs():
    """Create the tmp/spice work directory and copy the shared circuit include file into it.

    ngspice resolves .include paths relative to the circuit file, so the core
    subcircuit must live next to the generated per-job circuit files.
    """
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT_DIR / "models" / "spice" / "ladder_filter_core.cir", TMP_DIR / "ladder_filter_core.cir")
    shutil.copy2(
        ROOT_DIR / "models" / "spice" / "ladder_filter_core_cutoff_sweep.cir",
        TMP_DIR / "ladder_filter_core_cutoff_sweep.cir",
    )


def load_case_module(case_name):
    module_name = f"testbench.spice.case_{case_name}"
    return importlib.import_module(module_name)


def replace_assignments(text, circuit_params, control_params):
    """Patch .param and set lines in a SPICE circuit text with given values.

    circuit_params updates `.param name = ...` lines; control_params updates
    `set name = ...` lines in the .control block.  Raises ValueError if a
    named assignment is not found in the text.
    """
    for name, value in circuit_params.items():
        pattern = rf"^(\s*\.param\s+{re.escape(name)}\s*=\s*)(.+?)\s*$"
        text, count = re.subn(pattern, rf"\g<1>{value}", text, flags=re.MULTILINE)
        if count == 0:
            raise ValueError(f".param {name} not found in circuit file")

    for name, value in control_params.items():
        pattern = rf"^(\s*set\s+{re.escape(name)}\s*=\s*)(.+?)\s*$"
        text, count = re.subn(pattern, rf"\g<1>{value}", text, flags=re.MULTILINE)
        if count == 0:
            raise ValueError(f"set {name} not found in circuit file")

    return text


def run_ngspice(circuit_file):
    """Run ngspice in batch mode, returning a CompletedProcess.

    Uses Popen instead of run() so that a KeyboardInterrupt can terminate the
    subprocess cleanly before re-raising.
    """
    ngspice = find_ngspice()
    proc = subprocess.Popen(
        [ngspice, "-b", str(circuit_file)],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        stdout, stderr = proc.communicate()
    except KeyboardInterrupt:
        proc.terminate()
        proc.wait()
        raise
    return subprocess.CompletedProcess(proc.args, proc.returncode, stdout, stderr)


def append_rows_to_csv(csv_file, fieldnames, rows):
    """Append dict rows to a CSV file, writing the header only when creating the file."""
    csv_file.parent.mkdir(parents=True, exist_ok=True)
    write_header = not csv_file.exists()

    with csv_file.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerows(rows)


def list_cases():
    cases_dir = Path(__file__).parent
    for p in sorted(cases_dir.glob("case_*.py")):
        print(p.stem.removeprefix("case_"))


def parse_args():
    parser = argparse.ArgumentParser(description="SPICE test frontend")
    parser.add_argument("--case", help="SPICE test case name")
    parser.add_argument("--list", action="store_true", help="List available test cases")
    parser.add_argument("--output", help="Override output CSV path")
    parser.add_argument("--append", action="store_true", help="Append to existing normalized CSV")
    return parser.parse_known_args()


def main():
    try:
        return _main()
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 1


def _main():
    args, remaining = parse_args()

    if args.list:
        list_cases()
        return 0

    if not args.case:
        print("error: --case is required (use --list to see available cases)", file=sys.stderr)
        return 1

    ensure_dirs()

    case_module = load_case_module(args.case)

    case_parser = argparse.ArgumentParser(
        prog=f"{Path(sys.argv[0]).name} --case {args.case}",
        description=f"SPICE case: {args.case}",
    )
    case_module.add_arguments(case_parser)
    case_args = case_parser.parse_args(remaining)

    jobs = case_module.build_jobs(case_args, ROOT_DIR, BUILD_DIR)
    if not jobs:
        print("No jobs to run.", file=sys.stderr)
        return 1

    normalized_csv = (
        Path(args.output)
        if args.output
        else case_module.get_normalized_csv_path(case_args, ROOT_DIR, BUILD_DIR)
    )
    if normalized_csv.exists() and not args.append:
        normalized_csv.unlink()

    failed = 0
    total = len(jobs)

    for i, job in enumerate(jobs):
        template_file = job["circuit_file"]
        generated_file = job["generated_circuit_file"]

        if not template_file.exists():
            print(f"Circuit file not found: {template_file}", file=sys.stderr)
            failed += 1
            continue

        generated_file.parent.mkdir(parents=True, exist_ok=True)

        text = template_file.read_text(encoding="utf-8")
        text = replace_assignments(
            text,
            job.get("circuit_params", {}),
            job.get("control_params", {}),
        )
        generated_file.write_text(text, encoding="utf-8")

        print(f'[{i + 1}/{total}] {job["job_name"]}')
        result = run_ngspice(generated_file)

        if result.returncode != 0:
            if result.stderr:
                print(result.stderr, end="", file=sys.stderr)
            print(f'ngspice failed: {job["job_name"]}', file=sys.stderr)
            failed += 1
            continue

        wrdata_file = job.get("wrdata_file")
        if wrdata_file and (not wrdata_file.exists() or wrdata_file.stat().st_size == 0):
            if result.stderr:
                print(result.stderr, end="", file=sys.stderr)
            print(f'ngspice produced no output: {job["job_name"]}', file=sys.stderr)
            failed += 1
            continue

        try:
            rows = case_module.normalize_rows(job)
            append_rows_to_csv(
                normalized_csv,
                case_module.get_csv_fieldnames(),
                rows,
            )
        except Exception as exc:
            print(f'Failed to normalize output for {job["job_name"]}: {exc}', file=sys.stderr)
            failed += 1
            continue

    if not failed:
        print(f'wrote: {normalized_csv}')

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
