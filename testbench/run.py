# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Unified CLI: run one case for selected models and plot the result."""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

from testbench.case_metadata import CASE_OPTIONS
from testbench.case_metadata import STABLE_CASE_NAMES
from testbench.locking import file_lock
from testbench.paths import BUILD_DIR, ROOT_DIR

# 'all' runs the stable cases only; experimental cases have no backend modules
# under testbench/spice/ or testbench/plot/.
ALL_CASES = STABLE_CASE_NAMES

# (argparse attribute, C++ flag, SPICE flag) for every per-case override.
_CASE_ARG_MAPPINGS = (
    ("sampling_rate", "--sampling-rate", "--sampling-rate"),
    ("resonance_k", "--resonance-k", "--resonance-k"),
    ("input_amp", "--input-amp", "--input-amp"),
    ("duration", "--duration", "--duration"),
    ("cutoff", "--cutoff", "--cutoff"),
    ("cutoff_start", "--cutoff-start", "--cutoff-start"),
    ("cutoff_end", "--cutoff-end", "--cutoff-end"),
    ("steps_per_octave", "--steps-per-octave", "--steps-per-octave"),
    ("f_start", "--f-start", "--f-start"),
    ("f_end", "--f-end", "--f-end"),
    ("input_freq", "--input-freq", "--input-freq"),
    ("record_cycles", "--record-cycles", "--record-cycles"),
    ("n_amps", "--n-amps", "--n-amps"),
    ("input_csv", "--input-csv", "--input-csv"),
)


def _build_parser(case_name=None):
    parser = argparse.ArgumentParser(
        description="Run a test case for selected models and generate a comparison plot."
    )
    parser.add_argument("case_name", nargs="?", help="case name, or 'all' for every case")
    parser.add_argument(
        "--models",
        dest="models",
        nargs="+",
        metavar="MODEL",
        help="model names; optional @sampling-rate suffix overrides the rate for that model",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="regenerate CSVs even if cached results already exist",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list available cases and models",
    )
    parser.add_argument(
        "--describe-case",
        metavar="CASE",
        help="show CLI options for a case",
    )
    parser.add_argument(
        "--plot-output",
        type=Path,
        default=None,
        help="override the output image path",
    )

    if case_name in CASE_OPTIONS:
        for flag, kwargs in CASE_OPTIONS[case_name]:
            parser.add_argument(flag, **kwargs)

    return parser


def parse_args(argv=None):
    base_args, _ = _build_parser().parse_known_args(argv)
    case_name = base_args.case_name or base_args.describe_case
    return _build_parser(case_name).parse_args(argv)


def _split_model_spec(model_spec):
    """Split ``name`` or ``name@rate`` into (name, rate_str | None).

    The suffix never passes through argparse, so it is validated here. The rate
    is returned as the original string because it is part of the CSV filename.
    """
    if "@" not in model_spec:
        return model_spec, None
    name, rate = model_spec.split("@", 1)
    try:
        rate_hz = float(rate)
    except ValueError:
        rate_hz = math.nan
    if not name or not math.isfinite(rate_hz) or rate_hz <= 0.0:
        raise SystemExit(f"error: invalid model spec {model_spec!r}; expected NAME or NAME@RATE_HZ")
    return name, rate


def _csv_path(case_name, model_name, sampling_rate=None):
    stem = model_name if sampling_rate is None else f"{model_name}@{sampling_rate}"
    return BUILD_DIR / "results" / case_name / f"{stem}.csv"


def _cache_key(case_name, model_name, effective_rate, args):
    """The request inputs that determine a generated CSV's contents.

    The CSV filename only encodes the model and its optional @rate suffix, so a
    run with ``--duration 1`` and a default run share one file. The key is stored
    next to the CSV and the CSV is reused only when the key matches exactly.
    Not covered: a rebuilt model or an edited --input-csv file still needs --force.
    Concurrent testbench-run processes are serialised per case by _run_case.
    """
    overrides = {
        attr: getattr(args, attr)
        for attr, _, _ in _CASE_ARG_MAPPINGS
        if attr != "sampling_rate" and getattr(args, attr, None) is not None
    }
    return {
        "case": case_name,
        "model": model_name,
        "sampling_rate": None if effective_rate is None else float(effective_rate),
        "overrides": overrides,
    }


def _cache_record(key, csv_out):
    """What is stored in the key file: the request plus the CSV it produced.

    The size and mtime tie the key to one specific file, so a CSV replaced by a
    direct backend run (``python -m testbench.spice ... --output``) no longer
    matches the key left behind by an earlier testbench-run.
    """
    try:
        stat = csv_out.stat()
        fingerprint = {"size": stat.st_size, "mtime_ns": stat.st_mtime_ns}
    except OSError:
        fingerprint = None
    return {"request": key, "csv": fingerprint}


def _key_path(csv_out):
    return csv_out.with_name(csv_out.name + ".key.json")


def _read_cache_key(key_path):
    try:
        return json.loads(key_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _write_cache_key(key_path, key):
    tmp_path = key_path.with_name(f"{key_path.name}.{os.getpid()}.partial")
    tmp_path.write_text(json.dumps(key, sort_keys=True), encoding="utf-8")
    os.replace(tmp_path, key_path)


def _print_list():
    proc = subprocess.run(
        [str(BUILD_DIR / "testbench"), "--list"],
        cwd=ROOT_DIR,
        check=True,
        text=True,
        capture_output=True,
    )
    lines = proc.stdout.splitlines()
    in_models = False
    for line in lines:
        print(line)
        if line == "cases:":
            print("  all")
            continue
        if line == "models:":
            in_models = True
            print("  spice")
            continue
        if in_models and not line.startswith("  "):
            in_models = False


def _append_case_args(cmd, args, *, backend):
    for attr, cpp_flag, spice_flag in _CASE_ARG_MAPPINGS:
        value = getattr(args, attr, None)
        if value is None:
            continue
        flag = cpp_flag if backend == "cpp" else spice_flag
        cmd.extend([flag, str(value)])


def _snapshot_path(csv_out):
    return csv_out.with_name(f"{csv_out.name}.{os.getpid()}.partial")


def _link_or_copy(src, dst):
    """Give ``dst`` the same content, size and mtime as ``src`` (same inode if possible)."""
    dst.unlink(missing_ok=True)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def _obtain_csv(case_name, model_spec, args):
    """Generate or reuse one model's CSV.  Returns (model_spec, csv_path, snapshot).

    ``snapshot`` is a private file (normally a hard link) holding exactly the
    data this request stands for; the caller plots from it and deletes it. The
    published ``csv_path`` can be replaced at any moment by a direct backend run
    (``python -m testbench.spice ... --output``), which takes no part in the
    per-case lock, so the runner never trusts that path after looking at it:

    - reuse: the published CSV is linked first and the key is compared against
      the link, so the file that was checked is the file that gets plotted;
    - generate: the backend writes the private file, its fingerprint goes into
      the key, and only then is it published. A CSV swapped in afterwards has a
      different fingerprint and is regenerated by the next run.

    The key is removed before generating and written only after the backend
    exits 0, so a crash at any point leaves a CSV without a matching key.
    The per-model @rate suffix takes priority over a CLI --sampling-rate.
    The CSV filename embeds the rate only when the @rate suffix is used.
    """
    model_name, model_rate = _split_model_spec(model_spec)
    effective_rate = model_rate or getattr(args, "sampling_rate", None)
    csv_out = _csv_path(case_name, model_name, model_rate)
    csv_out.parent.mkdir(parents=True, exist_ok=True)

    key = _cache_key(case_name, model_name, effective_rate, args)
    key_path = _key_path(csv_out)
    snapshot = _snapshot_path(csv_out)
    try:
        if not args.force:
            try:
                _link_or_copy(csv_out, snapshot)
            except OSError:
                pass  # nothing published yet
            else:
                if _read_cache_key(key_path) == _cache_record(key, snapshot):
                    return model_spec, csv_out, snapshot
        snapshot.unlink(missing_ok=True)
        key_path.unlink(missing_ok=True)

        if model_name == "spice":
            cmd = [sys.executable, "-m", "testbench.spice", case_name, "--output", str(snapshot)]
            _append_case_args(cmd, args, backend="spice")
        else:
            cmd = [
                str(BUILD_DIR / "testbench"),
                case_name,
                "--models",
                model_name,
                "--output",
                str(snapshot),
            ]
            _append_case_args(cmd, args, backend="cpp")

        if effective_rate is not None:
            cmd.extend(["--sampling-rate", str(effective_rate)])

        try:
            subprocess.run(cmd, cwd=ROOT_DIR, check=True)
        finally:
            # The SPICE driver locks its output path; this one is private to us.
            snapshot.with_name(snapshot.name + ".lock").unlink(missing_ok=True)

        record = _cache_record(key, snapshot)
        publish = snapshot.with_name(snapshot.name + ".publish.partial")
        try:
            _link_or_copy(snapshot, publish)
            os.replace(publish, csv_out)
        finally:
            publish.unlink(missing_ok=True)
        _write_cache_key(key_path, record)
        print(f"published: {csv_out}")
    except BaseException:
        snapshot.unlink(missing_ok=True)
        raise
    return model_spec, csv_out, snapshot


def run_one(case_name, model_spec, args):
    """Generate the CSV for one model/case.  Returns (model_spec, csv_path).

    Skips regeneration when the CSV exists, was generated from the same request
    (see _cache_key) and force is False. A CSV with no key file is regenerated.
    """
    model_spec, csv_out, snapshot = _obtain_csv(case_name, model_spec, args)
    snapshot.unlink(missing_ok=True)
    return model_spec, csv_out


def _run_case(case_name, args):
    """Generate (or reuse) every model's CSV for one case, then plot them.

    Requests with different overrides share one CSV path per model, so the whole
    check-generate-plot sequence holds a per-case lock: a concurrent
    testbench-run on the same case and build directory waits instead of
    regenerating the same files and writing the same figure. Different cases
    (and different build directories) still run in parallel. Correctness of the
    plotted data does not rest on the lock; see _obtain_csv.
    """
    case_dir = BUILD_DIR / "results" / case_name
    with file_lock(case_dir / ".lock", f"{case_dir}"):
        _run_case_locked(case_name, args)


def _run_case_locked(case_name, args):
    snapshots = []
    plot_model_names = []
    # An explicit --plot-output can be shared by runs of different cases, which
    # hold different locks: render to a sibling and publish it with a rename.
    plot_output = args.plot_output
    plot_partial = None
    if plot_output is not None and plot_output.suffix:
        plot_output = plot_output.resolve()
        plot_partial = plot_output.with_name(
            f"{plot_output.stem}.{os.getpid()}.partial{plot_output.suffix}"
        )
    try:
        for model_spec in args.models:
            model_spec, _, snapshot = _obtain_csv(case_name, model_spec, args)
            snapshots.append(snapshot)
            plot_model_names.append(model_spec)
        plot_target = plot_partial or plot_output
        subprocess.run(
            [
                sys.executable,
                "-m",
                "testbench.plot",
                case_name,
                "--input",
                *(str(snapshot) for snapshot in snapshots),
                "--models",
                *plot_model_names,
                *([] if plot_target is None else ["--output", str(plot_target)]),
            ],
            cwd=ROOT_DIR,
            check=True,
        )
        if plot_partial is not None:
            os.replace(plot_partial, plot_output)
            print(f"published: {plot_output}")
    finally:
        for path in (*snapshots, plot_partial):
            if path is not None:
                path.unlink(missing_ok=True)


def _print_all_summary(results):
    succeeded = [case_name for case_name, ok, _ in results if ok]
    failed = [(case_name, err) for case_name, ok, err in results if not ok]

    print("\nAll-case summary")
    print(f"  Succeeded: {len(succeeded)}/{len(results)}")
    if failed:
        print(f"  Failed: {len(failed)}/{len(results)}")
        for case_name, err in failed:
            print(f"  - {case_name}: {err}")
    else:
        print("  Failed: 0")

    print(f"  Output root: {BUILD_DIR / 'results'}")


def main():
    try:
        args = parse_args()

        if args.list:
            _print_list()
            return 0

        if args.describe_case:
            if args.describe_case != "all" and args.describe_case not in CASE_OPTIONS:
                raise SystemExit(
                    f"Case Not Found: {args.describe_case!r} (use --list to see available cases)"
                )
            parser = _build_parser(args.describe_case)
            parser.print_help()
            return 0

        if not args.case_name:
            _build_parser().print_usage(sys.stderr)
            raise SystemExit("error: case_name is required (or use --list)")
        if args.case_name != "all" and args.case_name not in CASE_OPTIONS:
            raise SystemExit(f"Case Not Found: {args.case_name!r}")
        if not args.models:
            raise SystemExit("error: --models is required")
        if args.case_name == "all" and args.plot_output is not None:
            raise SystemExit("error: --plot-output cannot be used with 'all'")
        # Reject a bad NAME@RATE before the first (possibly long) generation.
        for model_spec in args.models:
            _split_model_spec(model_spec)

        if args.case_name == "all":
            results = []
            for case_name in ALL_CASES:
                try:
                    _run_case(case_name, args)
                except subprocess.CalledProcessError as exc:
                    results.append((case_name, False, str(exc)))
                else:
                    results.append((case_name, True, ""))
            _print_all_summary(results)
            return 0 if all(ok for _, ok, _ in results) else 1

        _run_case(args.case_name, args)
        return 0
    except KeyboardInterrupt:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
