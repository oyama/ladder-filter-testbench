# SPDX-License-Identifier: MIT
"""Regression tests for defects that produced wrong results without an error.

Covers the Python side: the run cache, 'all' case membership, CLI value
validation, concurrent runs, and atomic SPICE output. The C++ side is covered
in test_cpp_integrity.py.
"""

import importlib
import importlib.util
import os
import subprocess
import sys
import threading

import pytest

from testbench import case_metadata, paths, run
from testbench.spice import __main__ as spice_main

CASE = "nonlinear_harmonic_spectra"


# ── 'all' case membership ─────────────────────────────────────────────────────


def test_all_cases_excludes_experimental_cases():
    experimental = {case.name for case in case_metadata.CASE_METADATA if case.experimental}
    assert experimental, "expected the .inc file to declare experimental cases"
    assert not experimental & set(run.ALL_CASES)


@pytest.mark.parametrize("case_name", run.ALL_CASES)
def test_every_case_run_by_all_has_spice_and_plot_backends(case_name):
    assert importlib.util.find_spec(f"testbench.spice.case_{case_name}") is not None
    assert importlib.util.find_spec(f"testbench.plot.case_{case_name}") is not None


def test_experimental_cases_remain_addressable_by_name():
    assert "audio_rate_cutoff_fm" in case_metadata.CASE_OPTIONS


# ── Run cache identity ────────────────────────────────────────────────────────


@pytest.fixture
def fake_backend(monkeypatch, tmp_path):
    """Replace the backend subprocess with one that writes the requested CSV."""
    calls = []

    def fake_run(cmd, cwd, check):
        calls.append(cmd)
        output = cmd[cmd.index("--output") + 1]
        with open(output, "w", encoding="utf-8") as f:
            f.write(f"generation {len(calls)}\n")

    monkeypatch.setattr(run, "BUILD_DIR", tmp_path)
    monkeypatch.setattr(run.subprocess, "run", fake_run)
    return calls


def _run(extra=()):
    args = run.parse_args([CASE, "--models", "juce", *extra])
    return run.run_one(CASE, "juce", args)[1]


def test_identical_request_reuses_cached_csv(fake_backend):
    _run()
    _run()
    assert len(fake_backend) == 1


def test_override_after_default_regenerates(fake_backend):
    _run()
    _run(["--duration", "1"])
    assert len(fake_backend) == 2


def test_default_after_override_regenerates(fake_backend):
    """The override run writes to the same filename as the default run."""
    _run(["--duration", "1"])
    csv_path = _run()
    assert len(fake_backend) == 2
    assert csv_path.read_text(encoding="utf-8") == "generation 2\n"


def test_sampling_rate_override_is_part_of_the_cache_key(fake_backend):
    _run()
    _run(["--sampling-rate", "48000"])
    assert len(fake_backend) == 2


def test_csv_without_key_is_regenerated(fake_backend, tmp_path):
    csv_path = run._csv_path(CASE, "juce")
    csv_path.parent.mkdir(parents=True)
    csv_path.write_text("unknown provenance\n", encoding="utf-8")
    _run()
    assert len(fake_backend) == 1


def test_csv_replaced_behind_the_runner_is_regenerated(fake_backend):
    """A direct backend run can overwrite a keyed CSV with a different experiment."""
    csv_path = _run()
    csv_path.write_text("written directly by a backend, different request\n", encoding="utf-8")
    _run()
    assert len(fake_backend) == 2


def test_failed_generation_leaves_no_key(monkeypatch, tmp_path):
    _calls = []

    def ok_then_fail(cmd, cwd, check):
        _calls.append(cmd)
        if len(_calls) == 2:
            raise run.subprocess.CalledProcessError(1, cmd)
        with open(cmd[cmd.index("--output") + 1], "w", encoding="utf-8") as f:
            f.write("csv\n")

    monkeypatch.setattr(run, "BUILD_DIR", tmp_path)
    monkeypatch.setattr(run.subprocess, "run", ok_then_fail)
    csv_path = _run()
    assert run._key_path(csv_path).exists()
    with pytest.raises(run.subprocess.CalledProcessError):
        run.run_one(CASE, "juce", run.parse_args([CASE, "--models", "juce", "--force"]))
    assert not run._key_path(csv_path).exists()


# ── Concurrent runs sharing one build directory ───────────────────────────────


def _join_all(threads, timeout=30):
    for thread in threads:
        thread.join(timeout)
    assert not any(thread.is_alive() for thread in threads), "deadlock: a worker never finished"


def _content_backend(monkeypatch, tmp_path, after_write=None):
    """Fake backend whose CSV content names its request; records what each plot read."""
    plotted = {}

    def fake_run(cmd, cwd, check):
        duration = cmd[cmd.index("--duration") + 1] if "--duration" in cmd else "default"
        if "testbench.plot" in cmd:
            with open(cmd[cmd.index("--input") + 1], encoding="utf-8") as f:
                plotted[threading.current_thread().name] = f.read()
            return
        with open(cmd[cmd.index("--output") + 1], "w", encoding="utf-8") as f:
            f.write(duration)
        if after_write is not None:
            after_write(duration)

    monkeypatch.setattr(run, "BUILD_DIR", tmp_path)
    monkeypatch.setattr(run.subprocess, "run", fake_run)
    return plotted


def _assert_key_matches_published_csv(requests):
    """A stored key that is accepted must describe the CSV that is published."""
    csv_path = run._csv_path(CASE, "juce")
    content = csv_path.read_text(encoding="utf-8")
    stored = run._read_cache_key(run._key_path(csv_path))
    for name, args in requests.items():
        if stored == run._cache_record(run._cache_key(CASE, "juce", None, args), csv_path):
            assert content == name


def _requests():
    return {
        "default": run.parse_args([CASE, "--models", "juce"]),
        "1.0": run.parse_args([CASE, "--models", "juce", "--duration", "1"]),
    }


def test_concurrent_runs_of_one_case_keep_csv_key_and_plot_consistent(monkeypatch, tmp_path):
    """Two requests with different overrides share one CSV path per model."""
    first_wrote = threading.Event()
    second_wrote = threading.Event()

    def after_write(duration):
        if duration == "default":
            first_wrote.set()
            second_wrote.wait(0.5)  # let the other run overwrite the CSV if it can
        else:
            second_wrote.set()

    plotted = _content_backend(monkeypatch, tmp_path, after_write)
    requests = _requests()

    first = threading.Thread(
        target=run._run_case, args=(CASE, requests["default"]), name="default"
    )
    second = threading.Thread(target=run._run_case, args=(CASE, requests["1.0"]), name="1.0")
    first.start()
    assert first_wrote.wait(30)
    second.start()
    _join_all([first, second])

    assert plotted == {"default": "default", "1.0": "1.0"}
    _assert_key_matches_published_csv(requests)


@pytest.mark.parametrize("moment", ["before_publish", "before_plot"])
def test_direct_backend_write_is_never_cached_or_plotted_as_the_runners(
    monkeypatch, tmp_path, moment
):
    """A direct backend run takes no case lock and can replace the CSV at any time."""
    plotted = _content_backend(monkeypatch, tmp_path)
    target = tmp_path / "results" / CASE / "juce.csv"
    backend = run.subprocess.run
    real_write_key = run._write_cache_key

    def intrude():
        intruder = target.with_name("intruder.tmp")
        intruder.write_text("direct run, other request", encoding="utf-8")
        intruder.replace(target)

    def backend_then_intrude(cmd, cwd, check):
        backend(cmd, cwd, check)
        if moment == "before_publish" and "testbench.plot" not in cmd:
            intrude()

    def write_key_then_intrude(key_path, record):
        real_write_key(key_path, record)
        if moment == "before_plot":
            intrude()

    monkeypatch.setattr(run.subprocess, "run", backend_then_intrude)
    monkeypatch.setattr(run, "_write_cache_key", write_key_then_intrude)
    requests = _requests()
    run._run_case(CASE, requests["default"])

    assert plotted == {"MainThread": "default"}
    _assert_key_matches_published_csv(requests)
    assert list(target.parent.glob("*.partial")) == []


def test_relative_build_dir_is_anchored_at_the_repository_root(monkeypatch, tmp_path):
    monkeypatch.setenv("TESTBENCH_BUILD_DIR", "build-alt")
    monkeypatch.chdir(tmp_path)
    try:
        assert importlib.reload(paths).BUILD_DIR == paths.ROOT_DIR / "build-alt"
    finally:
        monkeypatch.delenv("TESTBENCH_BUILD_DIR")
        importlib.reload(paths)


# ── CLI value validation ──────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "spec", ["juce@abc", "juce@48000abc", "juce@-1", "juce@0", "juce@nan", "@1"]
)
def test_invalid_model_rate_suffix_is_rejected(spec):
    with pytest.raises(SystemExit, match="invalid model spec"):
        run._split_model_spec(spec)


def test_valid_model_rate_suffix_is_returned_verbatim():
    assert run._split_model_spec("teensy@44100") == ("teensy", "44100")
    assert run._split_model_spec("teensy") == ("teensy", None)


def test_main_rejects_bad_model_spec_before_running_anything(monkeypatch):
    def unexpected(*args, **kwargs):
        raise AssertionError("no backend should run")

    args = run.parse_args([CASE, "--models", "spice", "x@abc"])
    monkeypatch.setattr(run, "run_one", unexpected)
    monkeypatch.setattr(run, "parse_args", lambda argv=None: args)
    with pytest.raises(SystemExit, match="invalid model spec"):
        run.main()


@pytest.mark.parametrize(
    "flag,value",
    [
        ("--duration", "nan"),
        ("--duration", "inf"),
        ("--duration", "0"),
        ("--cutoff", "-5"),
        ("--sampling-rate", "-48000"),
        ("--resonance-k", "nan"),
    ],
)
def test_parse_args_rejects_non_finite_and_non_positive_values(flag, value):
    with pytest.raises(SystemExit):
        run.parse_args([CASE, "--models", "spice", f"{flag}={value}"])


def test_parse_args_accepts_zero_and_negative_where_meaningful():
    args = run.parse_args([CASE, "--models", "spice", "--resonance-k=0", "--input-amp=-0.1"])
    assert args.resonance_k == 0.0
    assert args.input_amp == -0.1


# ── Atomic SPICE output ───────────────────────────────────────────────────────


class _NoProgress:
    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def add_task(self, description, total, **kwargs):
        return 0

    def update(self, task_id, advance=0, current_job=None):
        pass


def _spice_driver(monkeypatch, tmp_path, failing_jobs=(), append=False):
    template = tmp_path / "template.cir"
    template.write_text(".param freq = 1000\n", encoding="utf-8")
    names = ["job_a", "job_b", "job_c"]

    case_module = type("CaseModule", (), {})()
    case_module.add_arguments = lambda parser: None
    case_module.build_jobs = lambda args, root_dir, build_dir: [
        {
            "job_name": name,
            "circuit_file": template,
            "generated_circuit_file": tmp_path / f"{name}.generated.cir",
            "wrdata_file": tmp_path / f"{name}.wrdata.txt",
        }
        for name in names
    ]
    case_module.get_normalized_csv_path = lambda args, root_dir, build_dir: tmp_path / "out.csv"
    case_module.normalize_rows = lambda job: [{"value": job["job_name"]}]
    case_module.get_csv_fieldnames = lambda: ["value"]

    def fake_run_ngspice(circuit_file):
        name = circuit_file.name.removesuffix(".generated.cir")
        (tmp_path / f"{name}.wrdata.txt").write_text("0 0\n", encoding="utf-8")
        returncode = 1 if name in failing_jobs else 0
        return type("Result", (), {"returncode": returncode, "stdout": "", "stderr": ""})()

    args = type(
        "Args",
        (),
        {"list": False, "case_name": "x", "output": None, "append": append, "bjt_model": None},
    )()
    monkeypatch.setattr(spice_main, "parse_args", lambda: (args, []))
    monkeypatch.setattr(spice_main, "ensure_dirs", lambda bjt_model=None: None)
    monkeypatch.setattr(spice_main, "load_case_module", lambda case_name: case_module)
    monkeypatch.setattr(spice_main, "run_ngspice", fake_run_ngspice)
    monkeypatch.setattr(spice_main, "Progress", _NoProgress)
    return tmp_path / "out.csv"


def test_spice_failure_keeps_previous_csv_and_leaves_no_partial(monkeypatch, tmp_path):
    out = _spice_driver(monkeypatch, tmp_path, failing_jobs={"job_b"})
    out.write_text("value\nprevious complete run\n", encoding="utf-8")

    assert spice_main._main() == 1

    assert out.read_text(encoding="utf-8") == "value\nprevious complete run\n"
    assert list(tmp_path.glob("*.partial")) == []


def test_spice_failure_without_previous_csv_publishes_nothing(monkeypatch, tmp_path):
    out = _spice_driver(monkeypatch, tmp_path, failing_jobs={"job_c"})

    assert spice_main._main() == 1

    assert not out.exists()
    assert list(tmp_path.glob("*.partial")) == []


def test_spice_success_replaces_previous_csv(monkeypatch, tmp_path):
    out = _spice_driver(monkeypatch, tmp_path)
    out.write_text("value\nprevious complete run\n", encoding="utf-8")

    assert spice_main._main() == 0

    assert out.read_text(encoding="utf-8").split() == ["value", "job_a", "job_b", "job_c"]
    assert list(tmp_path.glob("*.partial")) == []


def test_spice_append_extends_previous_csv(monkeypatch, tmp_path):
    out = _spice_driver(monkeypatch, tmp_path, append=True)
    out.write_text("value\nearlier\n", encoding="utf-8")

    assert spice_main._main() == 0

    rows = out.read_text(encoding="utf-8").split()
    assert rows == ["value", "earlier", "job_a", "job_b", "job_c"]


_APPEND_WORKER = """
import sys, time
from pathlib import Path
from testbench.spice import __main__ as spice_main

work, label = Path(sys.argv[1]), sys.argv[2]
template = work / "template.cir"

class Case:
    add_arguments = staticmethod(lambda parser: None)
    get_normalized_csv_path = staticmethod(lambda args, root, build: work / "out.csv")
    normalize_rows = staticmethod(lambda job: [{"value": label}])
    get_csv_fieldnames = staticmethod(lambda: ["value"])

    @staticmethod
    def build_jobs(args, root, build):
        return [{
            "job_name": label,
            "circuit_file": template,
            "generated_circuit_file": work / f"{label}.generated.cir",
            "wrdata_file": work / f"{label}.wrdata.txt",
        }]

def run_ngspice(circuit_file):
    # Runs after this process has taken its copy of the CSV. Hold here until the
    # other appender has taken its copy too (it cannot, if writers are serialised).
    (work / f"{label}.copied").touch()
    deadline = time.monotonic() + 1.0
    while len(list(work.glob("*.copied"))) < 2 and time.monotonic() < deadline:
        time.sleep(0.01)
    (work / f"{label}.wrdata.txt").write_text("0 0")
    return type("Result", (), {"returncode": 0, "stdout": "", "stderr": ""})()

spice_main.ensure_dirs = lambda bjt_model=None: None
spice_main.load_case_module = lambda name: Case
spice_main.run_ngspice = run_ngspice
sys.argv = ["spice", "x", "--append"]
raise SystemExit(spice_main.main())
"""


def test_concurrent_spice_appends_both_land(tmp_path):
    """Two real processes: each append is a read-modify-write of the same CSV."""
    (tmp_path / "template.cir").write_text(".param freq = 1000\n", encoding="utf-8")
    out = tmp_path / "out.csv"
    out.write_text("value\nearlier\n", encoding="utf-8")
    env = {**os.environ, "TESTBENCH_BUILD_DIR": str(tmp_path / "build")}
    procs = [
        subprocess.Popen(
            [sys.executable, "-c", _APPEND_WORKER, str(tmp_path), label],
            cwd=run.ROOT_DIR,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for label in ("first", "second")
    ]
    results = [proc.communicate(timeout=60) for proc in procs]

    assert [proc.returncode for proc in procs] == [0, 0], results
    rows = out.read_text(encoding="utf-8").split()
    assert rows[:2] == ["value", "earlier"]
    assert sorted(rows[2:]) == ["first", "second"]
    assert list(tmp_path.glob("*.partial")) == []


def test_spice_append_refuses_csv_with_different_columns(monkeypatch, tmp_path):
    out = _spice_driver(monkeypatch, tmp_path, append=True)
    out.write_text("old_column\nearlier\n", encoding="utf-8")

    assert spice_main._main() == 1

    assert out.read_text(encoding="utf-8") == "old_column\nearlier\n"
    assert list(tmp_path.glob("*.partial")) == []


def test_spice_output_symlink_is_updated_not_replaced(monkeypatch, tmp_path):
    out = _spice_driver(monkeypatch, tmp_path)
    target = tmp_path / "real.csv"
    target.write_text("value\nold\n", encoding="utf-8")
    out.symlink_to(target)

    assert spice_main._main() == 0

    assert out.is_symlink()
    assert target.read_text(encoding="utf-8").split() == ["value", "job_a", "job_b", "job_c"]
