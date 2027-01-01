"""Run a Harbor agent independently of the kubectl stream used to start it."""

import asyncio
import os
import random
import shlex
import tempfile
from pathlib import Path
from uuid import uuid4

from cosmosforge.core.agent_usage import (
    PARTIAL_CLAUDE_LOG,
    PARTIAL_CLAUDE_LOG_MAX_BYTES,
)
from cosmosforge.core.k8s.scheduling.trace import (
    ThinkingTokenCoalescer,
    compact_file,
    compacted_prefix_matches,
)
from cosmosforge.core.k8s.scheduling.transport import KubernetesTransportError

POLL_OUTAGE_LIMIT_SEC = 600
TRACE_CHUNK_BYTES = 1024 * 1024
TRACE_LIMIT_BYTES = PARTIAL_CLAUDE_LOG_MAX_BYTES


def share_claude_log(directory):
    """Store a compact checkpoint when the full stream extends that checkpoint."""
    checkpoint = directory / PARTIAL_CLAUDE_LOG
    raw_log = directory / "claude-code.txt"
    if (raw_log.is_symlink() or not raw_log.is_file()
            or raw_log.stat().st_size > TRACE_LIMIT_BYTES or checkpoint.is_symlink()):
        return
    temporary = directory / f".{PARTIAL_CLAUDE_LOG}.compact-{uuid4().hex}"
    try:
        if checkpoint.exists() and not compacted_prefix_matches(checkpoint, raw_log):
            return
        info = compact_file(raw_log, temporary)
        if not info["merged"]:
            temporary.unlink()
            temporary.hardlink_to(raw_log)
        temporary.replace(checkpoint)
        fd = os.open(directory, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        temporary.unlink(missing_ok=True)


def is_agent_command(command):
    # Harbor runs the reference solution as a potentially long-lived agent.
    return (command == "(/solution/solve.sh) > /logs/agent/oracle.txt 2>&1"
            or ("pi --print --mode json " in command and "tee /logs/agent/pi.txt" in command)
            or "claude --verbose --output-format=stream-json " in command
            or ("codex exec " in command and "tee /logs/agent/codex.txt" in command))


async def run(environment, script, *, user_command=()):
    root = f"/tmp/cf-agent-{uuid4().hex}"
    quoted = shlex.quote(root)

    async def shell(command, *, check=True, timeout=180):
        return await environment._call(
            ["exec", environment.pod, "--", *environment._guard(["/bin/bash", "-c", command])],
            check=check, replay_short_request=True, timeout=timeout,
        )

    # Keep the supervisor and command file private. The shell reads it via
    # stdin after dropping privileges, so the agent cannot change the launcher.
    command = (shlex.join([*user_command, "/bin/bash", "-s"]) + ' <"$1/agent.sh"'
               if user_command else '/bin/bash "$1/agent.sh"')
    supervisor = (
        'printf "%s\n" "$BASHPID" >"$1/pid"; '
        f'{command} >"$1/stdout" 2>"$1/stderr"; rc=$?; '
        'printf "%s\n" "$rc" >"$1/status.tmp" && mv "$1/status.tmp" "$1/status"'
    )
    launch = (
        f"command -v setsid >/dev/null || exit 125; "
        f"if mkdir {quoted}/started 2>/dev/null; then "
        f"setsid -f /bin/bash -c {shlex.quote(supervisor)} _ {quoted} </dev/null >/dev/null 2>&1; fi"
    )
    finished = False
    code = None
    paths = getattr(environment, "trial_paths", None)
    trace = None
    trace_compactor = None
    trace_source = f"{quoted}/stdout"
    if paths and b"claude --verbose --output-format=stream-json " in script:
        trace = paths.trial_dir / "agent" / PARTIAL_CLAUDE_LOG
        trace_compactor = ThinkingTokenCoalescer()
    elif paths and b"(/solution/solve.sh) > /logs/agent/oracle.txt 2>&1" in script:
        trace = paths.trial_dir / "agent" / "oracle.partial.txt"
        trace_source = "/logs/agent/oracle.txt"
    offset = 0
    try:
        with tempfile.TemporaryDirectory() as temporary:
            local = Path(temporary) / "agent.sh"
            local.write_bytes(script)
            # Keep prompt or environment data in an owner-only directory.
            await shell(f"umask 077; mkdir -p -- {quoted}")
            await environment.upload_file(local, root + "/agent.sh")
        code, _, error = await shell(launch, check=False)
        if code == 125:
            return None  # Minimal task images may lack setsid.
        if code:
            raise RuntimeError(error.decode(errors="replace"))
        loop = asyncio.get_running_loop()
        last_poll = loop.time()
        while True:
            try:
                poll = f"if test -f {quoted}/status; then cat {quoted}/status; fi"
                if trace is not None and offset < TRACE_LIMIT_BYTES:
                    # Checkpoint the tee output while the task container is still alive.
                    length = min(TRACE_CHUNK_BYTES, TRACE_LIMIT_BYTES - offset)
                    poll = (f"status=$(cat {quoted}/status 2>/dev/null); printf '%s\\n' \"$status\"; "
                            f"tail -c +{offset + 1} {trace_source} 2>/dev/null "
                            f"| head -c {length}")
                    _, body, _ = await shell(poll)
                    status, _, chunk = body.partition(b"\n")
                    if chunk:
                        try:
                            trace.parent.mkdir(parents=True, exist_ok=True)
                            compacted = trace_compactor.feed(chunk) if trace_compactor else chunk
                            if compacted:
                                with trace.open("ab") as stream:
                                    stream.write(compacted)
                            offset += len(chunk)
                        except OSError:
                            # A checkpoint failure must not stop the agent.
                            trace = None
                else:
                    _, status, _ = await shell(poll)
            except KubernetesTransportError as exc:
                if loop.time() - last_poll >= POLL_OUTAGE_LIMIT_SEC:
                    raise KubernetesTransportError(
                        f"Kubernetes agent status unavailable for {POLL_OUTAGE_LIMIT_SEC}s: {exc}"
                    ) from exc
                await asyncio.sleep(random.uniform(25, 35))
                continue
            last_poll = loop.time()
            if status.strip():
                finished = True
                break
            if getattr(environment, "model_bridge", None):
                from cosmosforge.core.k8s.scheduling.diagnostics import container_exit

                paths = getattr(environment, "trial_paths", None)
                detail = await container_exit(
                    environment._kubectl, environment.pod,
                    ["exec", environment.pod, "-c", "model-bridge", "--"],
                    paths.trial_dir if paths else None)
                if detail:
                    raise RuntimeError(detail)
            await asyncio.sleep(random.uniform(25, 35))

        async def read(name):
            deadline = loop.time() + POLL_OUTAGE_LIMIT_SEC
            with tempfile.TemporaryDirectory() as temporary:
                local = Path(temporary) / name
                while True:
                    try:
                        await asyncio.wait_for(
                            environment.download_file(root + "/" + name, local),
                            timeout=max(0, deadline - loop.time()))
                        return local.read_bytes()
                    except (KubernetesTransportError, TimeoutError):
                        if loop.time() >= deadline:
                            raise
                        await asyncio.sleep(min(3, max(0, deadline - loop.time())))

        # Await both readers before cleanup, including on failure. Otherwise
        # gather's first exception can delete files still being downloaded.
        results = await asyncio.gather(read("stdout"), read("stderr"), return_exceptions=True)
        for result in results:
            if isinstance(result, BaseException):
                raise result
        stdout, stderr = results
        return int(status), stdout, stderr
    finally:
        if trace is not None and trace_compactor is not None:
            try:
                tail = trace_compactor.finish()
                if tail:
                    trace.parent.mkdir(parents=True, exist_ok=True)
                    with trace.open("ab") as stream:
                        stream.write(tail)
            except OSError:
                pass
        try:
            if not finished and code != 125:
                kill = (shlex.join([*user_command, "/bin/bash", "-c", 'kill -KILL -- "$1"', "_"])
                        if user_command else "kill -KILL --")
                await shell(f'if read -r pid <{quoted}/pid && [[ "$pid" =~ ^[1-9][0-9]*$ ]]; '
                            f'then {kill} "-$pid" 2>/dev/null || true; fi', check=False, timeout=10)
            await shell(f"rm -rf -- {quoted}", check=False, timeout=10)
        except (RuntimeError, OSError, TimeoutError):
            # The Pod lifetime and attempt cleanup still fence the process.
            pass
