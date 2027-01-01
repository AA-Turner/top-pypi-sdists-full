"""Run a separate offline Harbor verifier on a Landlock-capable guest kernel."""

import asyncio
import io
import json
import math
import os
from pathlib import Path
import re
import shlex
import tarfile
import tempfile
import uuid

from harbor.environments.base import ExecResult


async def _docker(*args, output=asyncio.subprocess.PIPE):
    proc = await asyncio.create_subprocess_exec(
        "docker", *args, stdout=output, stderr=asyncio.subprocess.PIPE)
    try:
        out, err = await proc.communicate()
    except BaseException:
        if proc.returncode is None:
            proc.kill()
        await proc.wait()
        raise
    if proc.returncode:
        raise RuntimeError(f"Verifier VM {args[0]} failed: {err[-500:].decode(errors='replace')}")
    return out


def _command(directory, config, command, cwd, env):
    values = dict(item.split("=", 1) for item in config["Env"] if "=" in item)
    values.update(env or {})
    work = cwd or config["WorkingDir"] or "/"
    script = ["set -e", "cd " + shlex.quote(work)]
    script.extend("export " + shlex.quote(f"{k}={v}") for k, v in values.items()
                  if re.fullmatch(r"[a-zA-Z_]\w*", k))
    script.append("exec /bin/bash -c " + shlex.quote(command))
    data = ("\n".join(script) + "\n").encode()
    with tarfile.open(directory / "command.tar", "w") as tar:
        member = tarfile.TarInfo("cf-command")
        member.mode = 0o600
        member.size = len(data)
        tar.addfile(member, io.BytesIO(data))


def _logs(directory):
    with tarfile.open(directory / "logs.tar", "r:") as tar:
        for member in tar:
            if not (member.isfile() or member.isdir()):
                raise tarfile.FilterError("Unsupported verifier log entry")
            tar.extract(member, directory / "logs", filter="data")
        if not tar.offset or tar.fileobj.read(512) != bytes(512):
            raise RuntimeError("Incomplete verifier VM logs")


async def execute(environment, image, command, cwd, env, user):
    if environment._resolve_user(user) not in (None, 0, "0", "root"):
        raise ValueError("The Landlock verifier VM requires a root supervisor")
    result = await environment._run_docker_compose_command(["ps", "-q", "main"])
    container = result.stdout.strip()
    if not re.fullmatch("[a-f0-9]{12,64}", container):
        raise RuntimeError("Cannot identify the Harbor verifier container")
    config = json.loads(await _docker("inspect", "--format", "{{json .Config}}", container))
    if config.get("User") not in ("", "0", "root", "0:0", "root:root") and user is None:
        raise ValueError("Landlock verifier image requires a root supervisor")
    cpus = environment._effective_cpus or 1
    memory = environment._effective_memory_mb or 2048
    storage = environment._effective_storage_mb or 4096
    trial = environment.trial_paths.trial_dir
    with tempfile.TemporaryDirectory(dir=trial) as temp:
        directory = Path(temp)
        with (directory / "root.tar").open("wb") as stream:
            await _docker("export", container, output=stream)
        _command(directory, config, command, cwd or environment.task_env_config.workdir,
                 environment._merge_env(env))
        name = "cf-verifier-vm-" + uuid.uuid4().hex
        disk = storage + math.ceil((directory / "root.tar").stat().st_size / 2**20 * 1.2)
        try:
            with (trial / "verifier-vm.log").open("wb") as console:
                await _docker("run", "--rm", "--pull=never", "--name", name, "--network=none",
                              "--cap-drop=ALL", "--security-opt=no-new-privileges", "--read-only",
                              "--user", f"{os.getuid()}:{os.getgid()}", "--cpus", str(cpus),
                              "--memory", f"{memory + 512}m", "-v", f"{directory}:/work",
                              image, str(math.ceil(cpus)), str(memory), str(disk), str(storage),
                              output=console)
        finally:
            try:
                await _docker("rm", "-f", name)
            except RuntimeError as exc:
                if "No such container" not in str(exc):
                    raise
        with (trial / "verifier-vm.log").open("rb") as log:
            log.seek(max(0, os.fstat(log.fileno()).st_size - 2048))
            status = re.search(rb"(?m)^CF_VERIFIER_EXIT=(\d+)\r?$", log.read())
        if not status:
            raise RuntimeError("Landlock verifier VM did not complete")
        _logs(directory)
        await _docker("cp", str(directory / "logs") + "/.", container + ":/logs/verifier")
        return ExecResult(return_code=int(status[1]), stdout="", stderr="")
