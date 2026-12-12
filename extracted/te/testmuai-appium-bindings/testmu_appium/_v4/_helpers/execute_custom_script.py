"""execute_custom_script — run a script/binary as a deterministic step.

Backs the testmd @executor primitive on mobile runs. The executor runs on the
host, not the device. The appium binding is a SYNCHRONOUS world (its generated
code awaits nothing), so this helper is a plain sync ``subprocess.run`` — unlike
the playwright binding's async variant. Captures combined stdout+stderr to
``<cwd>/tmp/executor-<exec_id>.log`` and returns the result.

A non-zero exit code is DATA (returned in the result dict), not an exception.
Raises only on unusable input (empty command), timeout, or a spawn failure.
"""
import logging
import os
import shlex
import signal
import subprocess
import time

from ._executor_log import executor_log_path

_log = logging.getLogger("testmu")


def _eval_assert(spec, exit_code, stdout, stderr):
    if exit_code != spec.get("exit", 0):
        return f"exit {exit_code} != expected {spec.get('exit', 0)}"
    if "stdout_contains" in spec and spec["stdout_contains"] not in stdout:
        return f"stdout missing {spec['stdout_contains']!r}"
    if "stderr_contains" in spec and spec["stderr_contains"] not in stderr:
        return f"stderr missing {spec['stderr_contains']!r}"
    return None


def _run_in_group(argv, *, input=None, stderr=subprocess.PIPE, cwd=None, env=None, timeout=None):
    """``subprocess.run`` in a process group of its own; on timeout the whole
    group is killed, so a shell that started a server or a sleep does not
    outlive the step. Raises ``subprocess.TimeoutExpired`` like ``run``."""
    posix = os.name == "posix"
    proc = subprocess.Popen(
        argv, stdin=subprocess.PIPE if input is not None else None,
        stdout=subprocess.PIPE, stderr=stderr, cwd=cwd, env=env,
        start_new_session=posix,
    )
    try:
        out, err = proc.communicate(input=input, timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            if posix:
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
        except (ProcessLookupError, PermissionError):
            pass
        proc.wait()
        raise
    return subprocess.CompletedProcess(argv, proc.returncode, out, err)


def execute_custom_script(command, script=None, env=None, cwd=None, timeout=60, exec_id="", pre_setup=None, assert_spec=None):
    if not command or not str(command).strip():
        raise RuntimeError("execute_custom_script: empty command")

    workdir = cwd or os.getcwd()
    # Log path resolved by the shared rule (spec §5.2) — OS temp by default,
    # overridable via KANE_EXECUTOR_LOG_DIR — NOT under the subprocess cwd.
    log_path = executor_log_path(exec_id)

    argv = shlex.split(str(command))
    child_env = {**os.environ, **{k: str(v) for k, v in (env or {}).items()}}
    started = time.monotonic()

    # pre_setup — provisioning run before the command on every run (replay/export
    # path); a non-zero exit fails the step, like authoring.
    if pre_setup and str(pre_setup).strip():
        try:
            pre = _run_in_group(
                ["bash", "-c", str(pre_setup)], stderr=subprocess.STDOUT,
                cwd=workdir, env=child_env, timeout=float(timeout),
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"execute_custom_script: pre_setup timed out after {timeout}s")
        if pre.returncode != 0:
            detail = (pre.stdout.decode(errors="replace") if pre.stdout else "").strip()
            raise RuntimeError(f"execute_custom_script: pre_setup failed (exit {pre.returncode}): {detail}")

    _log.info("    [execute_custom_script] %s", command)

    try:
        proc = _run_in_group(
            argv,
            input=script.encode() if script else None,
            cwd=workdir,
            env=child_env,
            timeout=float(timeout),
        )
    except FileNotFoundError as e:
        raise RuntimeError(f"execute_custom_script: command not found: {command}") from e
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"execute_custom_script: timed out after {timeout}s")

    stdout = proc.stdout.decode(errors="replace") if proc.stdout else ""
    stderr = proc.stderr.decode(errors="replace") if proc.stderr else ""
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
    if assert_spec is not None:
        why = _eval_assert(assert_spec, proc.returncode, stdout, stderr)
        if why:
            raise RuntimeError(f"execute_custom_script: assert failed — {why}")
    return result
