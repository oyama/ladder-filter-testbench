"""Tests for quiet KeyboardInterrupt handling in user-facing CLIs."""

import io
from contextlib import redirect_stderr
from contextlib import redirect_stdout

from testbench import report
from testbench import run
from testbench.audio import __main__ as audio_main
from testbench.plot import __main__ as plot_main
from testbench.spice import __main__ as spice_main
from testbench.video import __main__ as video_main


def test_run_main_returns_one_on_keyboard_interrupt(monkeypatch):
    monkeypatch.setattr(
        run, "parse_args", lambda argv=None: (_ for _ in ()).throw(KeyboardInterrupt())
    )

    assert run.main() == 1


def test_audio_main_returns_one_on_keyboard_interrupt(monkeypatch):
    monkeypatch.setattr(
        audio_main, "parse_args", lambda: (_ for _ in ()).throw(KeyboardInterrupt())
    )

    assert audio_main.main() == 1


def test_video_main_returns_one_on_keyboard_interrupt(monkeypatch):
    monkeypatch.setattr(
        video_main, "parse_args", lambda argv=None: (_ for _ in ()).throw(KeyboardInterrupt())
    )

    assert video_main.main([]) == 1


def test_plot_main_returns_one_on_keyboard_interrupt(monkeypatch):
    monkeypatch.setattr(plot_main, "parse_args", lambda: (_ for _ in ()).throw(KeyboardInterrupt()))

    assert plot_main.main() == 1


def test_report_main_returns_one_on_keyboard_interrupt(monkeypatch):
    monkeypatch.setattr(
        report.argparse.ArgumentParser,
        "parse_args",
        lambda self: (_ for _ in ()).throw(KeyboardInterrupt()),
    )

    assert report.main() == 1


def test_spice_main_returns_one_without_stderr_on_keyboard_interrupt(monkeypatch):
    monkeypatch.setattr(spice_main, "_main", lambda: (_ for _ in ()).throw(KeyboardInterrupt()))

    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        rc = spice_main.main()

    assert rc == 1
    assert stdout.getvalue() == ""
    assert stderr.getvalue() == ""
