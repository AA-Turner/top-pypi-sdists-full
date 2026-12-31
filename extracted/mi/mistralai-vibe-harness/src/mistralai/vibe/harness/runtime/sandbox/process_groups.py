"""Stop a cancelled sandbox command's processes: SIGTERM to its process group, then SIGKILL.

A sandbox host that runs each command under `sh -c` in a process group of its own, and ends
that group with SIGKILL when the call ends, kills the sandbox helper before it can stop the bash
command, whose guard runs in a session of its own; the helper has the guard stop the command on
SIGTERM. Such a host
sends each command whose request sets `stop_process_group_on_cancel` through
`record_process_group`, and when it cancels one, first runs `stop_process_group_script` in the
sandbox, as a command of its own. It sends other commands as given: they start no session of
their own, so the host's SIGKILL ends them.

POSIX sh only: the sandbox's `sh` may be dash.
"""

import shlex
from typing import Literal

from ...sandbox_helpers import running_calls

type ProcessGroupStopOutcome = Literal["stopped", "killed", "not_started"]
"""What a stop did: the group ended within the grace (or had already), the group got SIGKILL, or
no group was recorded to stop."""

# TODO: stop a cancelled command through the helper's `stop_bash`, as an interrupted call is
# stopped, and remove this module.
PROCESS_GROUP_STOP_GRACE_SECONDS = running_calls.STOP_GRACE_SECONDS
"""How long a stopped command's processes get between SIGTERM and SIGKILL, as on the local host
sandbox and in a stop of an interrupted call."""

PROCESS_GROUP_FILE_PREFIX = "/tmp/.vibe-harness-process-group-"  # noqa: S108
"""Where a command writes its process group, for a stop to read. Every command in the sandbox runs
as the same user, which can signal its processes anyway."""


def process_group_file(run_id: str) -> str:
    """The file in the sandbox that holds the process group of the command run as ``run_id``."""

    return f"{PROCESS_GROUP_FILE_PREFIX}{run_id}"


def record_process_group(command: str, group_file: str) -> str:
    """``command``, after it writes its process group to ``group_file``.

    The host's ``sh`` leads the command's process group, so ``$$`` names it. All on the command's
    first line, so the line numbers its errors show stay its own. A sandbox where the file cannot
    be written runs the command alone. It adds no process: a shell that runs the last command in
    its own process still does, so a command started at a process limit fails as it would alone.
    So nothing removes the file when the command ends: `stop_process_group_script` removes it, and
    the files of commands that have ended.
    """

    return f"{{ echo $$ >{shlex.quote(group_file)}; }} 2>/dev/null; {command}"


def stop_process_group_script(
    group_file: str,
    *,
    grace_seconds: int = PROCESS_GROUP_STOP_GRACE_SECONDS,
    group_file_prefix: str = PROCESS_GROUP_FILE_PREFIX,
) -> str:
    """The command that sends SIGTERM to the process group in ``group_file``, then SIGKILL to what
    is left of it after ``grace_seconds``.

    It waits up to a second for the group, which a command cancelled as it starts may not have
    written yet. It prints its `ProcessGroupStopOutcome`, which `read_process_group_stop_outcome`
    reads. Then it removes ``group_file`` and every file named ``group_file_prefix`` and more
    whose group has ended, which the commands that ended left behind.
    """

    return _STOP_SCRIPT.format(
        group_file=shlex.quote(group_file),
        tries=grace_seconds * 10,
        group_files=f"{shlex.quote(group_file_prefix)}*",
    )


def read_process_group_stop_outcome(output: str) -> ProcessGroupStopOutcome | None:
    """The outcome a `stop_process_group_script` printed, or None for output it does not print."""

    match output.strip():
        case "stopped" | "killed" | "not_started" as outcome:
            return outcome
        case _:
            return None


# `-s`: `echo $$ >file` creates the file empty before it writes the group. dash's `kill -0`
# takes no `--`. A group of 0 or 1 would signal the stop's own group, or every process. The sweep
# keeps an empty file, which a command that is starting has not written yet (`read` fails on it),
# and the file of a group that still runs; it removes the rest with one `rm`, once the outcome is
# printed. The names go through "$@", so none is split or expanded.
_STOP_SCRIPT = """\
stop() {{
  waits=10
  while [ ! -s {group_file} ] && [ "$waits" -gt 0 ]; do sleep 0.1; waits=$((waits - 1)); done
  if [ ! -s {group_file} ]; then echo not_started; return; fi
  read -r group <{group_file}
  case "$group" in ''|*[!0-9]*) echo not_started; return ;; esac
  if [ "$group" -le 1 ]; then echo not_started; return; fi
  if ! kill -s TERM -- "-$group" 2>/dev/null; then echo stopped; return; fi
  tries={tries}
  while [ "$tries" -gt 0 ] && kill -0 "-$group" 2>/dev/null; do
    sleep 0.1
    tries=$((tries - 1))
  done
  if kill -0 "-$group" 2>/dev/null; then
    kill -s KILL -- "-$group" 2>/dev/null
    echo killed
    return
  fi
  echo stopped
}}
stop
set -- {group_file}
for file in {group_files}; do
  read -r group <"$file" 2>/dev/null || continue
  case "$group" in ''|*[!0-9]*) set -- "$@" "$file"; continue ;; esac
  kill -0 "-$group" 2>/dev/null || set -- "$@" "$file"
done
rm -f -- "$@" 2>/dev/null
exit 0
"""


__all__ = [
    "PROCESS_GROUP_FILE_PREFIX",
    "PROCESS_GROUP_STOP_GRACE_SECONDS",
    "ProcessGroupStopOutcome",
    "process_group_file",
    "read_process_group_stop_outcome",
    "record_process_group",
    "stop_process_group_script",
]
