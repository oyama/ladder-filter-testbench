# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Entry point for running ngspice test cases.

Loads a case module by name, generates parameterised circuit files, runs
ngspice in batch mode, normalises the raw output, and appends the results to
a case CSV file.
"""

import argparse
import csv
import importlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from testbench.locking import file_lock
from testbench.paths import BUILD_DIR, ROOT_DIR
from testbench.spice import spice_tmp_dir

try:
    from rich.progress import BarColumn
    from rich.progress import MofNCompleteColumn
    from rich.progress import Progress
    from rich.progress import SpinnerColumn
    from rich.progress import TextColumn
    from rich.progress import TimeElapsedColumn
    from rich.progress import TimeRemainingColumn
except ModuleNotFoundError:
    class _NoOpColumn:
        def __init__(self, *args, **kwargs):
            pass

    SpinnerColumn = BarColumn = MofNCompleteColumn = TimeElapsedColumn = TimeRemainingColumn = (
        TextColumn
    ) = _NoOpColumn  # type: ignore[assignment]

    class Progress:  # type: ignore[no-redef]
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def add_task(self, description, total, **kwargs):
            return 0

        def update(self, task_id, advance=0, current_job=""):
            pass

TMP_DIR = spice_tmp_dir(BUILD_DIR)


def find_ngspice():
    exe = shutil.which("ngspice")
    if exe is None:
        raise FileNotFoundError(
            "ngspice was not found in PATH. Please install ngspice and ensure it is available."
        )
    return exe


def ensure_dirs(bjt_model=None):
    """Create the tmp/spice work directory and copy the shared circuit include file into it.

    ngspice resolves .include paths relative to the circuit file, so the core
    subcircuit must live next to the generated per-job circuit files.
    If bjt_model is given (e.g. 'tis97'), copies ladder_filter_core_{bjt_model}.cir
    instead of the default ladder_filter_core.cir.
    """
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    if bjt_model:
        src = ROOT_DIR / "models" / "spice" / f"ladder_filter_core_{bjt_model}.cir"
        if not src.exists():
            raise FileNotFoundError(f"BJT model core file not found: {src}")
    else:
        src = ROOT_DIR / "models" / "spice" / "ladder_filter_core.cir"
    shutil.copy2(src, TMP_DIR / "ladder_filter_core.cir")


def load_case_module(case_name):
    if "." in case_name:
        return importlib.import_module(case_name)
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


_NGSPICE_ERROR_KEYWORDS = (
    "timestep too small",
    "singular matrix",
    "iteration limit reached",
    "fatal error",
)


def ngspice_error_line(stdout, stderr):
    """Return the first ngspice fatal-solver message in the output, or None.

    ngspice can exit 0 while printing a convergence error (e.g. "Timestep too
    small") and writing a truncated transient, so a zero return code and a
    non-empty wrdata file are not enough to trust the result.
    """
    for stream in (stderr, stdout):
        if not stream:
            continue
        for line in stream.splitlines():
            low = line.lower()
            if any(kw in low for kw in _NGSPICE_ERROR_KEYWORDS):
                return line.strip()
    return None


def append_rows_to_csv(csv_file, fieldnames, rows):
    """Append dict rows to a CSV file, writing the header only when creating the file."""
    csv_file.parent.mkdir(parents=True, exist_ok=True)
    write_header = not csv_file.exists()

    with csv_file.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerows(rows)


def append_header_mismatch(csv_file, fieldnames):
    """Return the existing header if it differs from fieldnames, else None.

    Appending rows under a different header (e.g. a CSV written before a column
    was added) would publish a malformed file.
    """
    with csv_file.open("r", newline="", encoding="utf-8") as f:
        header = next(csv.reader(f), [])
    return header if header != list(fieldnames) else None


def list_cases():
    cases_dir = Path(__file__).parent
    for p in sorted(cases_dir.glob("case_*.py")):
        print(p.stem.removeprefix("case_"))


def parse_args():
    parser = argparse.ArgumentParser(description="SPICE test frontend")
    parser.add_argument("case_name", nargs="?", help="SPICE test case name or fully qualified module name")
    parser.add_argument("--list", action="store_true", help="List available test cases")
    parser.add_argument("--output", help="Override output CSV path")
    parser.add_argument("--append", action="store_true", help="Append to existing normalized CSV")
    parser.add_argument(
        "--bjt-model",
        default=None,
        metavar="MODEL",
        help="BJT model variant; selects ladder_filter_core_{MODEL}.cir instead of the default",
    )
    return parser.parse_known_args()


def main():
    try:
        return _main()
    except KeyboardInterrupt:
        return 1


def _main():
    args, remaining = parse_args()

    if args.list:
        list_cases()
        return 0

    if not args.case_name:
        parser = argparse.ArgumentParser(
            prog=Path(sys.argv[0]).name, description="SPICE test frontend"
        )
        parser.add_argument("case_name", nargs="?", help="SPICE test case name or fully qualified module name")
        parser.add_argument("--list", action="store_true", help="List available test cases")
        parser.print_usage(sys.stderr)
        print("error: case_name is required (use --list to see available cases)", file=sys.stderr)
        return 1

    ensure_dirs(bjt_model=args.bjt_model)

    case_module = load_case_module(args.case_name)

    case_parser = argparse.ArgumentParser(
        prog=f"{Path(sys.argv[0]).name} {args.case_name}",
        description=f"SPICE case: {args.case_name}",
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
    # Rows are appended job by job, so write to a unique sibling and publish it
    # with a rename only when every job succeeded. A failed or interrupted run
    # then leaves any previous CSV untouched instead of a partial reference that
    # the cache would later accept as complete.
    # resolve() so that an --output symlink keeps pointing at the updated file
    # instead of being replaced by the rename.
    normalized_csv = normalized_csv.resolve()
    normalized_csv.parent.mkdir(parents=True, exist_ok=True)
    # --append is a read-modify-write of the published CSV, so writers to one
    # output are serialised; otherwise two appends would each copy the same
    # original and the later rename would drop the other's rows.
    lock_path = normalized_csv.with_name(f"{normalized_csv.name}.lock")
    with file_lock(lock_path, str(normalized_csv)):
        partial_csv = normalized_csv.with_name(f"{normalized_csv.name}.{os.getpid()}.partial")
        partial_csv.unlink(missing_ok=True)

        failed = 0

        try:
            if args.append and normalized_csv.exists():
                fieldnames = case_module.get_csv_fieldnames()
                existing_header = append_header_mismatch(normalized_csv, fieldnames)
                if existing_header is not None:
                    print(
                        f"error: cannot append to {normalized_csv}: its columns "
                        f"{existing_header} differ from this case's {list(fieldnames)}. "
                        "Regenerate it without --append.",
                        file=sys.stderr,
                    )
                    return 1
                shutil.copy2(normalized_csv, partial_csv)

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                MofNCompleteColumn(),
                TimeElapsedColumn(),
                TimeRemainingColumn(),
                TextColumn("{task.fields[current_job]}"),
                transient=False,
            ) as progress:
                task_id = progress.add_task(
                    f"ngspice {args.case_name}", total=len(jobs), current_job=""
                )
                for job in jobs:
                    template_file = job["circuit_file"]
                    generated_file = job["generated_circuit_file"]
                    progress.update(task_id, current_job=job["job_name"])

                    if not template_file.exists():
                        print(f"Circuit file not found: {template_file}", file=sys.stderr)
                        failed += 1
                        progress.update(task_id, advance=1)
                        continue

                    generated_file.parent.mkdir(parents=True, exist_ok=True)

                    text = template_file.read_text(encoding="utf-8")
                    text = replace_assignments(
                        text,
                        job.get("circuit_params", {}),
                        job.get("control_params", {}),
                    )
                    generated_file.write_text(text, encoding="utf-8")

                    result = run_ngspice(generated_file)

                    if result.returncode != 0:
                        if result.stderr:
                            print(result.stderr, end="", file=sys.stderr)
                        print(f"ngspice failed: {job['job_name']}", file=sys.stderr)
                        failed += 1
                        progress.update(task_id, advance=1)
                        continue

                    solver_error = ngspice_error_line(result.stdout, result.stderr)
                    if solver_error:
                        print(solver_error, file=sys.stderr)
                        print(
                            f"ngspice reported a solver error despite exit 0: {job['job_name']}",
                            file=sys.stderr,
                        )
                        failed += 1
                        progress.update(task_id, advance=1)
                        continue

                    wrdata_file = job.get("wrdata_file")
                    if wrdata_file and (
                        not wrdata_file.exists() or wrdata_file.stat().st_size == 0
                    ):
                        if result.stderr:
                            print(result.stderr, end="", file=sys.stderr)
                        print(f"ngspice produced no output: {job['job_name']}", file=sys.stderr)
                        failed += 1
                        progress.update(task_id, advance=1)
                        continue

                    try:
                        rows = case_module.normalize_rows(job)
                        append_rows_to_csv(
                            partial_csv,
                            case_module.get_csv_fieldnames(),
                            rows,
                        )
                    except Exception as exc:
                        print(
                            f"Failed to normalize output for {job['job_name']}: {exc}",
                            file=sys.stderr,
                        )
                        failed += 1
                        progress.update(task_id, advance=1)
                        continue

                    progress.update(task_id, advance=1)

            if failed:
                return 1
            os.replace(partial_csv, normalized_csv)
        finally:
            partial_csv.unlink(missing_ok=True)

    print(f"wrote: {normalized_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
