"""Stop CUDA dependency installation and discard its incomplete build layer."""

import json
import os
import re
import signal
import subprocess
from contextlib import suppress
from time import monotonic, sleep

MESSAGE = "Tasks that require GPU support for oracle-nop or rollout are not supported."
_PACKAGE = re.compile(
    r"(?<![a-z0-9])(?:nvidia[-_][a-z0-9_-]*[-_]cu\d+[a-z0-9_.-]*|"
    r"(?:lib)?nvidia[-_](?:driver|compute|cuda)[a-z0-9_.-]*|"
    r"(?:lib)?cuda(?:[-_][a-z0-9_.-]+)?|cuda[-_]toolkit[a-z0-9_.-]*|"
    r"(?:lib)?(?:cudnn|cublas|cufft|curand|cusolver|cusparse|nccl|nvrtc)[a-z0-9_.-]*|"
    r"(?:torch|torchvision|torchaudio)[^\s/]*[+%](?:2b)?cu\d+[^\s/]*)",
    re.IGNORECASE,
)
_INSTALL = re.compile(
    r"\b(?:Collecting|Downloading|Using cached|Installing collected packages:|"
    r"Successfully installed|Unpacking|Setting up|Preparing to unpack|Get:\d+)\s+(.+)", re.IGNORECASE,
)
_STEP = re.compile(r"^(#\d+)\s+\[[^\]]+\]\s+RUN\s+(.+)$")


class UnsupportedGPUError(RuntimeError):
    """A permanent task rejection, including across Harbor JSON boundaries."""


def rejected(value):
    return MESSAGE in str(value)


def dependency(line):
    line = re.sub(r"^#\d+\s+(?:\d+(?:\.\d+)?\s+)?", "", line)
    match = _INSTALL.match(line)
    if match:
        package = _PACKAGE.search(match[1])
        if package:
            return package.group()
    # uv's installed-package list and conda's download/transaction tables.
    match = re.match(r"(?:\+\s+)?([\w.+-]+)(?:==|\s+\S+\s+\|)", line)
    if match and _PACKAGE.fullmatch(match[1]):
        return match[1]
    return None


def _stop(proc):
    if proc.poll() is None:
        with suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            with suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)


def _discard(args, command, log, env):
    # Cancellation releases the running step's writable filesystem. Remove its
    # now-unused cache record too, including partially installed dependencies.
    # BuildKit excludes in-use records, so concurrent builds remain protected.
    if not command:
        return
    builder = args[args.index("--builder") + 1] if "--builder" in args else "default"
    pattern = "from exec .*" + re.escape(command) + "$"
    cleanup = ["docker", "buildx", "prune", "--builder", builder, "--force",
               "--filter", "description~=" + json.dumps(pattern)]
    with log.with_name(log.stem + "-gpu-cleanup.log").open("ab") as stream:
        for attempt in range(3):
            try:
                result = subprocess.run(cleanup, stdout=stream, stderr=subprocess.STDOUT,
                                        env=env, timeout=30, check=False)
                if result.returncode == 0:
                    return
            except (OSError, subprocess.TimeoutExpired) as exc:
                stream.write((str(exc) + "\n").encode())
            sleep(attempt + 1)


def monitored_run(args, log, stream, *, env, timeout, export_deadline=None):
    """Follow plain build output without buffering whole logs in memory."""
    deadline = monotonic() + timeout
    commands = {}
    pending = b""
    position = stream.tell()
    with log.open("rb") as reader:
        reader.seek(position)
        with subprocess.Popen(args, stdout=stream, stderr=subprocess.STDOUT, env=env,
                              start_new_session=True) as proc:
            try:
                while True:
                    chunk = reader.read(65536)
                    pending += chunk
                    lines = pending.split(b"\n")
                    pending = lines.pop()
                    if proc.poll() is not None and not chunk:
                        lines.append(pending)
                        pending = b""
                    for raw in lines:
                        line = raw.decode("utf-8", errors="replace").strip()
                        # Changing registries cannot help once BuildKit is writing
                        # the local image. Finish under the original total deadline.
                        if export_deadline and re.fullmatch(r"#\d+ exporting to (?:image|oci image format|docker image format)", line):
                            if export_deadline > deadline:
                                timeout += export_deadline - deadline
                                deadline = export_deadline
                            export_deadline = None
                        step = _STEP.match(line)
                        if step:
                            commands[step[1]] = step[2]
                            continue
                        package = dependency(line)
                        if package:
                            finished = proc.poll() == 0
                            _stop(proc)
                            if finished and "-t" in args:
                                # Even a fast build can finish before its last
                                # output is read. Never retain a rejected image.
                                image = args[args.index("-t") + 1]
                                subprocess.run(["docker", "image", "rm", image],
                                               stdout=stream, stderr=subprocess.STDOUT,
                                               env=env, timeout=30, check=False)
                            _discard(args, commands.get(line.split(" ", 1)[0]), log, env)
                            message = f"{MESSAGE} Detected CUDA dependency: {package}. See {log}"
                            stream.write(("\n" + message + "\n").encode())
                            stream.flush()
                            raise UnsupportedGPUError(message)
                    if proc.poll() is not None and not chunk:
                        return subprocess.CompletedProcess(args, proc.returncode)
                    if monotonic() >= deadline:
                        raise subprocess.TimeoutExpired(args, timeout)
                    if not chunk:
                        sleep(0.1)
            finally:
                _stop(proc)
