# @scry.entry
# id: code.schedule-check-script~8129be83
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:scheduler"
#   - "scheduler"
#   - "topic:schedule-checks"
#   - "schedule-checks"
#   - "topic:script-check"
#   - "script-check"
# summary: >
#   The `script` kind of a schedule file's check (design
#   design.schedule-checks~0a841a52, sections 5 and 11): a committed
#   script's exit code decides (0 pass, 99 or skip_on_exit_code skip,
#   anything else error). refuse_scripts() is the loader's test (policy
#   off, real path outside script_paths, not an executable file); the
#   runner's test is that git tracks the file unchanged. The script runs
#   in its own process group with PATH, HOME, LANG and six REFLECT_
#   variables, output goes to files, a script whose stdout or stderr
#   passes 10 MB is stopped and is an error, 4096 bytes of each are kept
#   after redaction, and nothing it starts outlives the check. Also:
#   custom script, "the script is not committed", "the script printed
#   more than 10 MB", output size limit, disk full, exit 99, SIGTERM
#   SIGKILL, killpg, blob hash, checks folder, symlink refusal.
# rationale: >
#   A script check is code the box runs unattended on a timer, so what
#   may run, what it is given and how it is stopped sit in one place.
# applies: >
#   writing a check script for a schedule, changing which scripts may
#   run, debugging a script check that errors, changing how a script is
#   stopped or what environment it gets
# seeded_questions:
#   - "Why does my schedule say the script is not committed?"
#   - "Which environment variables does a check script get?"
#   - "What exit code makes a check script skip?"
#   - "script check process group timeout kill"
#   - "Why did my check script error with printed more than 10 MB?"
# @scry.entry.end
"""The `script` kind of a schedule check (design section 5).

A committed script decides by its exit code: 0 passes, 99 (or the
schedule's `skip_on_exit_code`) skips, anything else is an error. A
script whose stdout or stderr passes 10 MB is stopped. The
loader calls refuse_scripts(); the runner evaluates through `script`.
"""

from __future__ import annotations

import os
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, BinaryIO

from agent.lib import untrusted
from agent.lib.schedule_check import (
    DEFAULT_TIMEOUT_S,
    ERROR,
    PASS,
    POLICY_PATH,
    SKIP,
    Check,
    CheckError,
    Policy,
    Result,
    load_policy,
    register,
)
from agent.lib.schedule_check_kinds import Context
from agent.lib.secret_redact import redact

SKIP_CODE = 99
# SIGTERM at the time limit, SIGKILL this long after.
KILL_GRACE_S = 5
# What is read of each stream, so that it is redacted before it is cut.
READ_BYTES = 64 * 1024
GIT_TIMEOUT_S = 10.0
# How large each stream's file may grow, and how often the sizes are
# looked at while the script runs. Not RLIMIT_FSIZE: that would also
# limit files the script writes on purpose.
OUTPUT_FILE_LIMIT = 10 * 1024 * 1024
OUTPUT_POLL_S = 0.2
# The only variables a script gets from the runner's environment.
PASSED_ON = ("PATH", "HOME", "LANG")


# ---------------------------------------------------------------------------
# what may run
# ---------------------------------------------------------------------------

def _allowed(root: str, track: str, entry: str) -> str:
    """One `script_paths` entry as a folder on this box.

    Links are resolved up to the track's folder and no further, so that
    a track cannot link its `checks/` folder to somewhere else.
    """
    head, found, tail = entry.partition("{track}")
    if not found:
        return os.path.realpath(os.path.join(root, os.path.expanduser(entry)))
    base = os.path.realpath(os.path.join(root, os.path.expanduser(head + track)))
    return os.path.normpath(base + tail.replace("{track}", track))


def resolve_script(root: Path, track: str, path: str, policy: Policy) -> str:
    """The real path of a script that may run, or CheckError."""
    if not policy.script_checks:
        raise CheckError(f"script checks are off on this box ({POLICY_PATH})")
    real_root = os.path.realpath(root)
    real = os.path.realpath(os.path.join(real_root, os.path.expanduser(path)))
    folders = [_allowed(real_root, track, e) for e in policy.script_paths]
    if not any(real.startswith(f.rstrip(os.sep) + os.sep) for f in folders):
        shown = ", ".join(e.replace("{track}", track) for e in policy.script_paths)
        raise CheckError(
            f"`script` {path} is not inside a folder that {POLICY_PATH} "
            f"allows ({shown or 'none'})"
        )
    if not os.path.isfile(real) or not os.access(real, os.X_OK):
        raise CheckError(f"`script` {path} is not an executable regular file")
    return real


def refuse_scripts(check: Check, schedule_file: Path, policy: Policy) -> None:
    """The loader's test of every script in a check: no git, no run."""
    if check.kind == "script":
        place = Path(os.path.abspath(schedule_file)).parents
        if len(place) < 6:
            raise CheckError(
                "a `script` check needs a schedule file in a track's "
                "schedule folder"
            )
        resolve_script(place[5], place[1].name, check.params["path"], policy)
    for part in check.parts:
        refuse_scripts(part, schedule_file, policy)


def _git(folder: str, limit: float, *args: str) -> str | None:
    """One git command's output; None when git says no."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    done = subprocess.run(
        ["git", "-C", folder, *args],
        capture_output=True, text=True, env=env, timeout=limit,
        stdin=subprocess.DEVNULL,
    )
    return done.stdout.strip() if done.returncode == 0 else None


def committed_blob(real: str, limit: float) -> str | None:
    """The file's blob hash, or None when it is untracked or changed."""
    folder, name = os.path.split(real)
    if _git(folder, limit, "ls-files", "--error-unmatch", "--", name) is None:
        return None
    head = _git(folder, limit, "rev-parse", "--verify", "--quiet", f"HEAD:./{name}")
    # Hashing the file itself also sees an edit git was told to ignore.
    disk = _git(folder, limit, "hash-object", "--", name)
    return head if head is not None and head == disk else None


# ---------------------------------------------------------------------------
# the run
# ---------------------------------------------------------------------------

def _signal_group(pgid: int, sig: int) -> bool:
    try:
        os.killpg(pgid, sig)
    except (ProcessLookupError, PermissionError):
        return False
    return True


def _stop_group(proc: subprocess.Popen) -> None:
    """SIGTERM to the script's group, SIGKILL after the grace time."""
    _signal_group(proc.pid, signal.SIGTERM)
    until = time.monotonic() + KILL_GRACE_S
    while time.monotonic() < until:
        proc.poll()  # reap the leader, or the group never empties
        if not _signal_group(proc.pid, 0):
            break
        time.sleep(0.05)
    _signal_group(proc.pid, signal.SIGKILL)
    proc.wait()


def _over_limit(*streams: BinaryIO) -> bool:
    return any(os.fstat(f.fileno()).st_size > OUTPUT_FILE_LIMIT for f in streams)


def _wait(proc: subprocess.Popen, seconds: float, *streams: BinaryIO) -> bool:
    """Wait for the script to end or a stream to pass the limit.

    True when the time ran out first.
    """
    until = time.monotonic() + seconds
    while proc.poll() is None and not _over_limit(*streams):
        remaining = until - time.monotonic()
        if remaining <= 0:
            return True
        try:
            proc.wait(timeout=min(OUTPUT_POLL_S, remaining))
        except subprocess.TimeoutExpired:
            pass
    return False


def _kept(stream: BinaryIO) -> str:
    """The first 4096 bytes of a stream's file, redacted and then cut."""
    size = os.fstat(stream.fileno()).st_size
    stream.seek(0)
    text = redact(stream.read(READ_BYTES).decode("utf-8", "replace"))[0]
    kept = untrusted.cut(text)
    if size > READ_BYTES and kept == text:
        # Redaction shortened what was read below the limit.
        kept += f"\n[Output cut at {untrusted.OUTPUT_LIMIT} bytes.]"
    return kept


def _environment(context: Context) -> dict[str, str]:
    env = {k: os.environ[k] for k in PASSED_ON if k in os.environ}
    env.update(
        REFLECT_PROJECT=str(context.root),
        REFLECT_TRACK=context.track or "",
        REFLECT_SCHEDULE_ID=context.schedule_id,
        REFLECT_SCHEDULE_FILE=context.schedule_file,
        REFLECT_CHECK_LAST_CHECKED_AT=context.last_checked_at,
        REFLECT_CHECK_LAST_FIRED_AT=context.last_fired_at,
    )
    return env


def script(check: Check, context: Context) -> Result:
    path = check.params["path"]
    if not context.track:
        return Result(ERROR, "no track holds this check, so no script may run")
    try:
        real = resolve_script(context.root, context.track, path, load_policy())
    except CheckError as e:
        return Result(ERROR, str(e))

    def left() -> float:
        found = context.time_left()
        return DEFAULT_TIMEOUT_S if found is None else found

    if left() <= 0:
        return Result(ERROR, "the check timed out before the script started")
    blob = committed_blob(real, max(0.1, min(GIT_TIMEOUT_S, left())))
    if blob is None:
        return Result(ERROR, "the script is not committed")

    # Files, not pipes: output of any size neither fills memory nor stalls.
    # The runner has made this folder; `reflect schedule check`, which
    # writes nothing, may run before it exists.
    state = context.root / "agent" / "runtime" / "state" / "schedule-checks"
    spool = state if state.is_dir() else None
    timed_out = False
    with tempfile.TemporaryFile(dir=spool) as out, \
            tempfile.TemporaryFile(dir=spool) as err:
        try:
            proc = subprocess.Popen(
                [real, *check.params["args"]],
                stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                cwd=str(context.root), env=_environment(context),
                start_new_session=True,
            )
        except (OSError, ValueError) as e:
            why = getattr(e, "strerror", None) or str(e)
            return Result(ERROR, f"the script could not be started: {why}")
        try:
            if context.on_process:
                context.on_process(proc.pid)
            timed_out = _wait(proc, max(0.0, left()), out, err)
        finally:
            # Nothing the script started outlives the check.
            if proc.poll() is None:
                _stop_group(proc)
            else:
                _signal_group(proc.pid, signal.SIGKILL)
        # Asked again now that nothing writes: a script may pass the
        # limit and end by itself between two looks.
        flooded = _over_limit(out, err)
        matched: dict[str, Any] = {
            "script": path, "blob": blob, "exit_code": proc.returncode,
            "stdout": _kept(out), "stderr": _kept(err),
        }

    code = proc.returncode
    skip = check.params["skip_on_exit_code"] or SKIP_CODE
    if flooded:
        return Result(
            ERROR, "the script printed more than 10 MB and was stopped", matched
        )
    if timed_out:
        return Result(ERROR, "the script timed out and was stopped", matched)
    if code < 0:
        return Result(ERROR, f"the script was killed by signal {-code}", matched)
    status = PASS if code == 0 else SKIP if code == skip else ERROR
    return Result(status, f"the script exited {code}", matched)


register("script", script)
