"""Run a command under a time limit that ends everything the command started.

One job tests an installed wheel on several Pythons, and a hang in one of them
must end that Python's run, not the job. macOS has no `timeout` command, and the
Windows steps run in PowerShell, so CI takes the limit from here.
"""

import os
import signal
import subprocess
import sys

# The exit code of GNU timeout.
TIMED_OUT = 124


def kill_tree(process: subprocess.Popen[bytes]) -> None:
    """Kill the command and its children."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], check=False)
    else:
        os.killpg(process.pid, signal.SIGKILL)


def main(argv: list[str]) -> int:
    seconds, label, *command = argv
    process = subprocess.Popen(command, start_new_session=True)
    try:
        return process.wait(float(seconds))
    except subprocess.TimeoutExpired:
        # The newline: a stopped test run leaves its last line unfinished, and
        # GitHub reads a command only at the start of a line.
        print(
            f"\n::error title={label}::{label} hung: stopped after {seconds} s",
            flush=True,
        )
        kill_tree(process)
        process.wait()
        return TIMED_OUT
    except BaseException:
        kill_tree(process)
        raise


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
