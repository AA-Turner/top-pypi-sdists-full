"""execute_custom_script — run a script/binary as a deterministic step.

Backs the testmd @executor primitive. Runs a subprocess, captures combined
stdout+stderr to ``<cwd>/tmp/executor-<exec_id>.log``, and returns the result.

A non-zero exit code is DATA (returned in the result dict), not an exception —
the author asserts on it. Raises only on unusable input (empty command),
timeout, or a genuine spawn failure (command not found).
"""
import asyncio
import logging
import os
import shlex
import signal
import time

from testmu._executor_log import executor_log_path

_log = logging.getLogger("testmu")


def _eval_assert(spec, exit_code, stdout, stderr):
    """Deterministic assert (spec §11 / D7) — the SAME rules the runner applies
    at authoring, re-applied on replay so pass/fail matches. Empty spec still
    requires exit 0 (non-zero fails by default)."""
    if exit_code != spec.get("exit", 0):
        return f"exit {exit_code} != expected {spec.get('exit', 0)}"
    if "stdout_contains" in spec and spec["stdout_contains"] not in stdout:
        return f"stdout missing {spec['stdout_contains']!r}"
    if "stderr_contains" in spec and spec["stderr_contains"] not in stderr:
        return f"stderr missing {spec['stderr_contains']!r}"
    return None


async def _reap(proc):
    """Kill the process and everything it started, then wait for it."""
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except (ProcessLookupError, PermissionError):
        pass
    await proc.wait()


# Each command runs in a process group of its own, so a timeout takes its
# children down with it.
_GROUP = {"start_new_session": True} if os.name == "posix" else {}


async def execute_custom_script(command, script=None, env=None, cwd=None, timeout=60, exec_id="", pre_setup=None, assert_spec=None):
    if not command or not str(command).strip():
        raise RuntimeError("execute_custom_script: empty command")

    workdir = cwd or os.getcwd()
    # Log path is resolved by the shared rule (spec §5.2) — OS temp by default,
    # overridable via KANE_EXECUTOR_LOG_DIR — NOT under the subprocess cwd.
    log_path = executor_log_path(exec_id)

    argv = shlex.split(str(command))
    child_env = {**os.environ, **{k: str(v) for k, v in (env or {}).items()}}
    started = time.monotonic()

    # pre_setup — provisioning run before the command on EVERY run (this is the
    # replay/export/grid path; the runner's authoring path runs the same shell).
    # Idempotent expectation; a failure fails the step, exactly like authoring.
    if pre_setup and str(pre_setup).strip():
        _log.info("    [execute_custom_script:pre_setup]")
        pre = await asyncio.create_subprocess_exec(
            "bash", "-c", str(pre_setup),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
            cwd=workdir, env=child_env, **_GROUP,
        )
        try:
            pout, _ = await asyncio.wait_for(pre.communicate(), timeout=float(timeout))
        except asyncio.TimeoutError:
            await _reap(pre)
            raise RuntimeError(f"execute_custom_script: pre_setup timed out after {timeout}s")
        if pre.returncode != 0:
            detail = (pout.decode(errors="replace") if pout else "").strip()
            raise RuntimeError(f"execute_custom_script: pre_setup failed (exit {pre.returncode}): {detail}")

    _log.info("    [execute_custom_script] %s", command)

    try:
        proc = await asyncio.create_subprocess_exec(
            *argv,
            stdin=asyncio.subprocess.PIPE if script else None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=workdir,
            env=child_env,
            **_GROUP,
        )
    except FileNotFoundError as e:
        raise RuntimeError(f"execute_custom_script: command not found: {command}") from e

    try:
        out, err = await asyncio.wait_for(
            proc.communicate(script.encode() if script else None),
            timeout=float(timeout),
        )
    except asyncio.TimeoutError:
        await _reap(proc)
        raise RuntimeError(f"execute_custom_script: timed out after {timeout}s")

    stdout = out.decode(errors="replace") if out else ""
    stderr = err.decode(errors="replace") if err else ""
    with open(log_path, "w") as f:
        f.write(stdout)
        if stderr:
            f.write("\n--- stderr ---\n")
            f.write(stderr)

    result = {
        "exit_code": proc.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "duration": round(time.monotonic() - started, 3),
        "log_path": log_path,
    }
    # Assert on replay/export exactly as the runner did at authoring — when an
    # assert_spec is present, a failure RAISES (a non-zero exit is no longer
    # returned as bare data). Absent spec keeps the data-only contract.
    if assert_spec is not None:
        why = _eval_assert(assert_spec, proc.returncode, stdout, stderr)
        if why:
            raise RuntimeError(f"execute_custom_script: assert failed — {why}")
    return result
