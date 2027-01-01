"""The per-Python time limit of the installed-wheel tests."""

import subprocess
import sys
import time
from pathlib import Path

SCRIPT = Path(__file__).with_name("time_limit.py")


def limited(seconds: str, code: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            seconds,
            "Python 3.x",
            sys.executable,
            "-c",
            code,
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


def test_a_command_in_time_keeps_its_exit_code() -> None:
    done = limited("30", "raise SystemExit(3)")
    assert done.returncode == 3, done.stdout + done.stderr
    assert "::error" not in done.stdout


def test_a_hang_is_named_and_its_children_die(tmp_path: Path) -> None:
    mark = tmp_path / "still-alive"
    child = f"import time, pathlib; time.sleep(4); pathlib.Path({str(mark)!r}).touch()"
    parent = (
        "import subprocess, sys, time; "
        f"subprocess.Popen([sys.executable, '-c', {child!r}]); time.sleep(60)"
    )
    started = time.monotonic()
    done = limited("2", parent)
    assert done.returncode == 124, done.stdout + done.stderr
    assert "\n::error title=Python 3.x::Python 3.x hung" in done.stdout
    # The child holds the output pipes, so a survivor would delay this return.
    assert time.monotonic() - started < 30
    time.sleep(4)
    assert not mark.exists()
