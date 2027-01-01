"""Run a command that is killed with every process it started when it times out.

`subprocess.run(timeout=...)` kills only the process it started. A git command
that talks to a remote starts helpers such as `git-remote-http`, which would
keep running, with the credential in their environment, after the caller has
given up.
"""

import os
import signal
import subprocess
from pathlib import Path
from typing import Dict, List, Optional


def run_process_group(
    cmd: List[str],
    cwd: Path,
    env: Optional[Dict[str, str]],
    timeout: float,
    stdin: Optional[bytes] = None,
) -> "subprocess.CompletedProcess[bytes]":
    """Run `cmd` in a new process group and capture its output as bytes.

    Args:
        cmd: The command and its arguments.
        cwd: The folder to run the command in.
        env: The full environment of the command, or None to inherit ours.
        timeout: Seconds after which the command and everything it started
            are killed.
        stdin: Optional input for the command.

    Returns:
        The finished command, whatever its exit code.

    Raises:
        subprocess.TimeoutExpired: If the command runs past `timeout`. Every
            process of its group has been killed by then.
    """
    with subprocess.Popen(
        cmd,
        cwd=cwd,
        env=env,
        stdin=None if stdin is None else subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    ) as process:
        try:
            stdout, stderr = process.communicate(input=stdin, timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_group(process)
            stdout, stderr = process.communicate()
            raise subprocess.TimeoutExpired(cmd, timeout, stdout, stderr)
    return subprocess.CompletedProcess(cmd, process.returncode, stdout, stderr)


def _kill_group(process: "subprocess.Popen[bytes]") -> None:
    # Windows has no process groups to signal; `start_new_session` is ignored
    # there too, so only the process itself can be killed.
    if not hasattr(os, "killpg"):
        process.kill()
        return
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
