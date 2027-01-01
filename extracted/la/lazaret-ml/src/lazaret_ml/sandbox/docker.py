"""Run worker tasks in Docker containers under gVisor (``runsc``).

Every container is fresh, removed afterwards, and locked down: gVisor runtime, non-root
user, read-only root filesystem, all capabilities dropped, no new privileges, memory,
CPU and process limits, and an environment with no secrets. The only writable mount is
the run's quarantine folder.

Networking is either none at all, or (for downloads) an internal Docker network whose
only other member is the egress proxy. The proxy, also under gVisor, is the one
container joined to the outside, and it only reaches Hugging Face.

There is never a fallback to running on the host: if Docker, gVisor or the image is
missing, :class:`SandboxSetupError` is raised and the check that needed it fails. So is
a gVisor older than :data:`MIN_RUNSC` (a published escape chain to host root affects
earlier releases), or a runtime registered without ``--directfs=false``: with DirectFS
off, the sandbox opens host files through a separate gofer process instead of directly,
which removes one link of that chain.
"""

from __future__ import annotations

import ipaddress
import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import tempfile
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from importlib.resources import files as package_files
from pathlib import Path
from typing import Any, Protocol

import lazaret_ml
from lazaret_ml import __version__, run_log
from lazaret_ml.config import SandboxConfig
from lazaret_ml.sandbox.monitor import (
    Monitor,
    MonitorReport,
    MonitorSetupError,
    endpoint_from_config,
)

RUNTIME = "runsc"
# Same gVisor, with trace points reported to the monitor. Worker containers use it.
MONITORED_RUNTIME = "runsc-monitor"
# The oldest gVisor accepted. Xint's escape chain (systrap and DirectFS, December 2026)
# affects release-20261019.0 to release-20261109.0; it was fixed in 20261116.0 and the
# researchers advise 20261130.0 or later.
MIN_RUNSC = (20261130, 0)
IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}")
# A folder of quarantine a read-only task may still write: one plain name.
WRITABLE_NAME = re.compile(r"[a-z][a-z0-9-]{0,30}")
# How describe() names the worker image, as recorded in each step's sandbox check.
IMAGE_IN_DESCRIPTION = re.compile(r"image (\S+) \((sha256:[0-9a-f]{64})\)")
DIRECTFS_OFF = "--directfs=false"
_RUNSC_VERSION = re.compile(r"runsc version release-(\d{8})\.(\d+)")
IMAGE_REPO = "lazaret-worker"
# python:3.12-slim, multi-arch index digest. Bump on purpose, never float.
BASE_IMAGE = (
    "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
)
PROXY_PORT = 3128
NOBODY = 65534
PIDS_LIMIT = 256
DOCKER_TIMEOUT = 120
# systemd-resolved keeps the real upstream servers here; /etc/resolv.conf then only
# names 127.0.0.53, which a container cannot reach.
RESOLV_FILES = (Path("/run/systemd/resolve/resolv.conf"), Path("/etc/resolv.conf"))


class SandboxSetupError(Exception):
    """Docker, gVisor or the worker image is missing or broken. Never a pass."""


@dataclass
class TaskOutput:
    """What came back from one worker container."""

    result: dict[str, Any] | None
    error: str | None = None
    proxy_log: list[dict[str, Any]] = field(default_factory=list)
    # What gVisor saw inside the worker container, and the one address it may reach.
    monitor: MonitorReport | None = None
    container_id: str = ""
    proxy_address: str | None = None


@dataclass
class ProgramOutput:
    """What came back from a program run as a container's own process."""

    exit_code: int | None
    stdout: str
    stderr: str
    error: str | None = None
    monitor: MonitorReport | None = None
    container_id: str = ""


@dataclass
class _Ran:
    completed: Completed | None
    error: str | None
    monitor: MonitorReport
    container_id: str
    proxy_address: str | None
    proxy_log: list[dict[str, Any]]


class Sandbox(Protocol):
    def describe(self) -> str:
        """Check the sandbox is usable and say what it is. Raises SandboxSetupError."""
        ...

    def run_task(
        self,
        job: dict[str, Any],
        quarantine: Path,
        egress: bool,
        read_only: bool = False,
        writable: str | None = None,
    ) -> TaskOutput:
        """Run a worker task. ``read_only`` mounts quarantine read-only; ``writable`` then
        names the one folder of quarantine the task may still write."""
        ...

    def run_program(
        self,
        command: list[str],
        quarantine: Path,
        env: dict[str, str] | None = None,
        tmpfs_mb: int = 1024,
    ) -> ProgramOutput: ...


@dataclass
class Completed:
    returncode: int
    stdout: str
    stderr: str


Runner = Callable[[Sequence[str], float], Completed]


def run_command(argv: Sequence[str], timeout: float) -> Completed:
    started = time.monotonic()
    try:
        proc = subprocess.run(  # noqa: S603
            list(argv), capture_output=True, text=True, timeout=timeout, check=False
        )
    except FileNotFoundError:
        run_log.subprocess_done(argv[0], started, "not-found")
        raise SandboxSetupError("docker is not installed or not on PATH") from None
    except subprocess.TimeoutExpired:
        run_log.subprocess_done(argv[0], started, "timeout")
        raise
    run_log.subprocess_done(argv[0], started, proc.returncode)
    return Completed(proc.returncode, proc.stdout, proc.stderr)


def host_nameservers(files: Sequence[Path] = RESOLV_FILES) -> list[str]:
    """The host's DNS servers that a container can reach (not loopback)."""
    for path in files:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        servers = []
        for line in lines:
            parts = line.split()
            if len(parts) >= 2 and parts[0] == "nameserver":
                try:
                    address = ipaddress.ip_address(parts[1].split("%")[0])
                except ValueError:
                    continue
                if not address.is_loopback:
                    servers.append(str(address))
        if servers:
            return servers
    return []


# Written into the package by the release workflow: the image it published to GitHub's
# container registry for this version, pinned by digest. Absent in a source checkout.
PUBLISHED = "worker-image.txt"
_PINNED = re.compile(r"ghcr\.io/[a-z0-9][a-z0-9-]*/lazaret-worker@sha256:[0-9a-f]{64}")


def local_image() -> str:
    """The tag `lazaret sandbox build` gives the image it builds."""
    return f"{IMAGE_REPO}:{re.sub(r'[^A-Za-z0-9_.-]', '-', __version__)}"


def published_image() -> str | None:
    """This release's image on ghcr.io, pinned by digest, or None for a source checkout."""
    try:
        text = (package_files("lazaret_ml") / "data" / PUBLISHED).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    if not _PINNED.fullmatch(text.strip()):
        raise SandboxSetupError(f"data/{PUBLISHED} does not name a digest-pinned image")
    return text.strip()


def default_image() -> str:
    """The published image for this release when there is one, else the local build."""
    return published_image() or local_image()


class DockerSandbox:
    def __init__(
        self,
        config: SandboxConfig,
        run: Runner = run_command,
        docker: str = "docker",
        uid: int | None = None,
    ) -> None:
        self.config = config
        self.image = config.image or default_image()
        self.image_id: str | None = None
        self._run = run
        self._docker = docker
        host_uid = getattr(os, "getuid", lambda: NOBODY)()
        self.uid = uid if uid is not None else (host_uid if host_uid != 0 else NOBODY)

    # -- setup checks ------------------------------------------------------------

    def describe(self) -> str:
        info = self._docker_ok(["info", "--format", "{{json .Runtimes}}"], "docker is not running")
        try:
            runtimes = json.loads(info)
        except json.JSONDecodeError:
            raise SandboxSetupError("cannot read docker's runtimes") from None
        if not isinstance(runtimes, dict):
            raise SandboxSetupError("cannot read docker's runtimes")
        versions = set()
        for runtime in (RUNTIME, MONITORED_RUNTIME):
            if runtime not in runtimes:
                raise SandboxSetupError(
                    f"gVisor runtime {runtime} is not registered with docker; "
                    "see scripts/setup-wsl-sandbox.sh"
                )
            versions.add(self._check_runtime(runtime, runtimes[runtime]))
        self.monitor_socket()
        fix = "pull" if "@sha256:" in self.image else "build"
        image_id = self._docker_ok(
            ["image", "inspect", "--format", "{{.Id}}", self.image],
            f"worker image {self.image} not found; run `lazaret sandbox {fix}`",
        ).strip()
        if not IMAGE_ID.fullmatch(image_id):
            raise SandboxSetupError(f"cannot read the id of worker image {self.image}")
        # Containers start from this id, so a tag moved after this check changes nothing.
        self.image_id = image_id
        gvisor = ", ".join(sorted(versions))
        return f"docker + gVisor {gvisor} (DirectFS off), image {self.image} ({image_id})"

    def _check_runtime(self, name: str, entry: object) -> str:
        """The runtime's gVisor release, after checking its flags and version."""
        entry = entry if isinstance(entry, dict) else {}
        args = entry.get("runtimeArgs") or []
        if not isinstance(args, list) or DIRECTFS_OFF not in args:
            raise SandboxSetupError(
                f"gVisor runtime {name} is registered without {DIRECTFS_OFF}; "
                "see scripts/setup-wsl-sandbox.sh"
            )
        path = entry.get("path") or RUNTIME
        if not isinstance(path, str):
            raise SandboxSetupError(f"cannot read the path of gVisor runtime {name}")
        done = self._run([path, "--version"], DOCKER_TIMEOUT)
        found = _RUNSC_VERSION.search(done.stdout) if done.returncode == 0 else None
        if found is None:
            raise SandboxSetupError(f"cannot read the gVisor version of runtime {name}")
        release = (int(found.group(1)), int(found.group(2)))
        shown = f"release-{release[0]}.{release[1]}"
        if release < MIN_RUNSC:
            raise SandboxSetupError(
                f"gVisor {shown} is older than release-{MIN_RUNSC[0]}.{MIN_RUNSC[1]}, "
                "which fixes a published sandbox escape; upgrade runsc"
            )
        return shown

    def monitor_socket(self) -> Path:
        try:
            return endpoint_from_config(self.config.monitor_config)
        except MonitorSetupError as exc:
            raise SandboxSetupError(str(exc)) from None

    def _docker_ok(self, args: list[str], message: str) -> str:
        done = self._run([self._docker, *args], DOCKER_TIMEOUT)
        if done.returncode != 0:
            raise SandboxSetupError(message)
        return done.stdout

    # -- running tasks -------------------------------------------------------------

    def hardening(self, runtime: str = RUNTIME, tmpfs_mb: int = 64) -> list[str]:
        memory = f"{int(self.config.memory_gb * 1024)}m"
        return [
            f"--runtime={runtime}",
            "--read-only",
            f"--tmpfs=/tmp:rw,noexec,nosuid,nodev,size={tmpfs_mb}m",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            f"--user={self.uid}:{self.uid}",
            f"--memory={memory}",
            f"--memory-swap={memory}",
            f"--cpus={self.config.cpus}",
            f"--pids-limit={PIDS_LIMIT}",
            "--env=HOME=/tmp",
            "--workdir=/tmp",
        ]

    def run_task(
        self,
        job: dict[str, Any],
        quarantine: Path,
        egress: bool,
        read_only: bool = False,
        writable: str | None = None,
    ) -> TaskOutput:
        """Run a Lazaret worker task; its result is the last JSON line it prints."""
        command = ["python", "-I", "-m", "lazaret_ml.worker", "/job/job.json"]
        ran = self._run_container(
            command, quarantine, egress, read_only, job=job, writable=writable
        )
        if ran.completed is None:
            output = TaskOutput(None, ran.error)
        else:
            output = _parse_result(ran.completed)
        output.monitor = ran.monitor
        output.container_id = ran.container_id
        output.proxy_address = ran.proxy_address
        output.proxy_log = ran.proxy_log
        return output

    def run_program(
        self,
        command: list[str],
        quarantine: Path,
        env: dict[str, str] | None = None,
        tmpfs_mb: int = 1024,
    ) -> ProgramOutput:
        """Run a program from the image as the container's own process, with no network
        and quarantine mounted read-only. Used for the scanners."""
        ran = self._run_container(
            command, quarantine, False, True, tmpfs_mb=tmpfs_mb, env=env or {}
        )
        return ProgramOutput(
            exit_code=ran.completed.returncode if ran.completed else None,
            stdout=ran.completed.stdout if ran.completed else "",
            stderr=ran.completed.stderr if ran.completed else "",
            error=ran.error,
            monitor=ran.monitor,
            container_id=ran.container_id,
        )

    def _run_container(
        self,
        command: list[str],
        quarantine: Path,
        egress: bool,
        read_only: bool,
        job: dict[str, Any] | None = None,
        tmpfs_mb: int = 64,
        env: dict[str, str] | None = None,
        writable: str | None = None,
    ) -> _Ran:
        if writable is not None and (not read_only or not WRITABLE_NAME.fullmatch(writable)):
            raise SandboxSetupError(f"cannot make {writable!r} the only writable folder")
        self.describe()
        socket_path = self.monitor_socket()
        name = f"lazaret-{secrets.token_hex(4)}"
        quarantine.mkdir(parents=True, exist_ok=True)
        clear_exec_bits(quarantine)
        job_dir = Path(tempfile.mkdtemp(prefix="lazaret-job-"))
        network = "none"
        proxy_name = f"{name}-proxy"
        proxy_started = False
        address: str | None = None
        monitor: Monitor | None = None
        try:
            job_dir.chmod(0o755)
            try:
                monitor = Monitor(socket_path)
                monitor.start()
            except MonitorSetupError as exc:
                monitor = None
                raise SandboxSetupError(str(exc)) from None
            if egress:
                network = f"{name}-net"
                proxy_started = True
                address = self._start_proxy(proxy_name, network, job_dir)
            if job is not None:
                if address:
                    job = {**job, "proxy": f"http://{address}:{PROXY_PORT}"}
                job_file = job_dir / "job.json"
                job_file.write_text(json.dumps(job), encoding="utf-8")
                job_file.chmod(0o644)

            mode = "ro" if read_only else "rw"
            argv = [
                self._docker,
                "run",
                "--rm",
                f"--name={name}",
                f"--network={network}",
                f"--cidfile={job_dir / 'cid'}",
                *self.hardening(MONITORED_RUNTIME, tmpfs_mb),
                *[f"--env={key}={value}" for key, value in (env or {}).items()],
                f"--volume={quarantine.resolve()}:/quarantine:{mode}",
                *_writable_mount(quarantine, writable, self.uid),
                f"--volume={job_dir}:/job:ro",
                self.image_id or self.image,
                *command,
            ]
            timeout = self.config.timeout_minutes * 60
            try:
                done: Completed | None = self._run(argv, timeout)
            except subprocess.TimeoutExpired:
                self._run([self._docker, "kill", name], DOCKER_TIMEOUT)
                done = None
            except BaseException:
                # Cancelled: the container outlives the docker command that started it.
                self._run([self._docker, "rm", "-f", name], DOCKER_TIMEOUT)
                raise
            finally:
                report = monitor.stop()
                monitor = None
            return _Ran(
                completed=done,
                error=None if done else f"timed out after {self.config.timeout_minutes} minutes",
                monitor=report,
                container_id=_read_cid(job_dir / "cid"),
                proxy_address=f"{address}:{PROXY_PORT}" if address else None,
                proxy_log=self._proxy_log(proxy_name) if proxy_started else [],
            )
        finally:
            if monitor is not None:
                monitor.stop()
            if proxy_started:
                self._run([self._docker, "rm", "-f", proxy_name], DOCKER_TIMEOUT)
                self._run([self._docker, "network", "rm", network], DOCKER_TIMEOUT)
            shutil.rmtree(job_dir, ignore_errors=True)

    def _start_proxy(self, proxy_name: str, network: str, job_dir: Path) -> str:
        """Start the proxy and return its address on the internal network.

        It is created on the default bridge, so it uses the host's DNS servers, and
        joined to the internal network before it starts: gVisor cannot take new network
        interfaces once a container runs. The worker gets the proxy's IP address,
        because Docker's built-in DNS does not work under gVisor. For the same reason
        the proxy gets its own resolv.conf naming real DNS servers.
        """
        servers = [str(s) for s in self.config.dns] if self.config.dns else host_nameservers()
        if not servers:
            raise SandboxSetupError("no usable DNS server for the egress proxy; set sandbox.dns")
        resolv = job_dir / "resolv.conf"
        resolv.write_text("".join(f"nameserver {s}\n" for s in servers), encoding="utf-8")
        resolv.chmod(0o644)
        self._docker_ok(
            ["network", "create", "--internal", network], "cannot create the sandbox network"
        )
        self._docker_ok(
            [
                "create",
                f"--name={proxy_name}",
                "--network=bridge",
                f"--volume={resolv}:/etc/resolv.conf:ro",
                *self.hardening(MONITORED_RUNTIME),
                self.image_id or self.image,
                "python",
                "-I",
                "-m",
                "lazaret_ml.sandbox.proxy",
            ],
            "cannot create the egress proxy",
        )
        self._docker_ok(["network", "connect", network, proxy_name], "cannot connect the proxy")
        self._docker_ok(["start", proxy_name], "cannot start the egress proxy")
        template = f'{{{{(index .NetworkSettings.Networks "{network}").IPAddress}}}}'
        address = self._docker_ok(
            ["inspect", "--format", template, proxy_name], "cannot find the proxy's address"
        ).strip()
        if not re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", address):
            raise SandboxSetupError("the egress proxy has no address on the sandbox network")
        return address

    def _proxy_log(self, proxy_name: str) -> list[dict[str, Any]]:
        done = self._run([self._docker, "logs", proxy_name], DOCKER_TIMEOUT)
        events = []
        for line in done.stdout.splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                events.append(event)
        return events

    # -- the image -----------------------------------------------------------------

    def build_image(self) -> str:
        """Build the worker image from this installed copy of lazaret-ml.

        It is tagged :func:`local_image`; to use it in place of a published image, set
        ``sandbox.image`` to that tag.
        """
        package = Path(lazaret_ml.__file__).parent
        tag = local_image()
        with tempfile.TemporaryDirectory(prefix="lazaret-image-") as context:
            shutil.copytree(
                package,
                Path(context) / "lazaret_ml",
                # The published image is built before its digest is known, so it never
                # holds PUBLISHED; leave it out here too, to build the same image.
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", PUBLISHED),
            )
            (Path(context) / "Dockerfile").write_text(dockerfile(), encoding="utf-8")
            done = self._run([self._docker, "build", "--tag", tag, context], 1800)
            if done.returncode != 0:
                tail = "\n".join(done.stderr.strip().splitlines()[-10:])
                raise SandboxSetupError(f"image build failed:\n{tail}")
        return tag

    def pull_image(self) -> str:
        """Pull the configured image. Docker checks the bytes against a pinned digest."""
        done = self._run([self._docker, "pull", self.image], 1800)
        if done.returncode != 0:
            tail = "\n".join(done.stderr.strip().splitlines()[-5:])
            raise SandboxSetupError(f"pulling {self.image} failed:\n{tail}")
        return self.image


REQUIREMENTS = "worker-requirements.txt"
SITE_PACKAGES = "/usr/local/lib/python3.12/site-packages"


def dockerfile() -> str:
    """The worker image: pinned base, hash-locked packages, no telemetry, no network use.

    Bytecode is compiled at build time and never written at run time, because the
    root filesystem is read-only and a write outside quarantine is a monitor finding.
    """
    return f"""FROM {BASE_IMAGE} AS torch-source
ADD --checksum=sha256:ee40b8a4b4b2cf0670c6fd4f35a7ef23871af956fecb238fbf5da15a72650b1d \\
    https://download-r2.pytorch.org/whl/cpu/torch-2.10.0%2Bcpu-cp312-cp312-manylinux_2_28_x86_64.whl /torch.whl
COPY lazaret_ml/sandbox/audit_source.py /audit_source.py
RUN python /audit_source.py

FROM {BASE_IMAGE}
ENV PYTHONDONTWRITEBYTECODE=1 \\
    PROMPTFOO_DISABLE_TELEMETRY=1 \\
    ORT_DISABLE_TELEMETRY=1 \\
    DO_NOT_TRACK=1 \\
    HF_HUB_OFFLINE=1 \\
    PIP_NO_INPUT=1
COPY lazaret_ml/data/{REQUIREMENTS} /tmp/{REQUIREMENTS}
RUN pip install --no-cache-dir --disable-pip-version-check --require-hashes --no-deps \\
        -r /tmp/{REQUIREMENTS} \\
    && rm /tmp/{REQUIREMENTS}
RUN python -m venv --without-pip --system-site-packages /opt/audit \\
    && sed -i '1c#!/opt/audit/bin/python' /usr/local/bin/modelaudit
COPY --from=torch-source /reference/ /opt/audit/lib/python3.12/site-packages/
COPY lazaret_ml {SITE_PACKAGES}/lazaret_ml
RUN python -m compileall -q /usr/local/lib/python3.12
LABEL org.opencontainers.image.title="lazaret worker" lazaret.version="{__version__}" \\
    org.opencontainers.image.source="https://github.com/SartajBhuvaji/lazaret"
USER {NOBODY}:{NOBODY}
"""


def _writable_mount(quarantine: Path, writable: str | None, uid: int) -> list[str]:
    """The mount that makes one folder of a read-only quarantine writable.

    The folder belongs to the user the container runs as. When this process is root (the
    agent on a remote machine), containers run as nobody, so a folder made here would
    otherwise be root's and the task could not write to it.
    """
    if writable is None:
        return []
    folder = quarantine / writable
    folder.mkdir(exist_ok=True)
    geteuid = getattr(os, "geteuid", None)
    if geteuid is not None and geteuid() == 0:
        os.lchown(folder, uid, uid)
    return [f"--volume={folder.resolve()}:/quarantine/{writable}:rw"]


def clear_exec_bits(root: Path) -> None:
    """Make every file in quarantine non-executable before a container sees it.

    gVisor does not apply ``noexec`` to a bind mount, but it does check mode bits, so a
    downloaded file cannot be run, and a read-only quarantine cannot be changed. A
    program started anyway is still a monitor finding. Links are left alone.
    """
    try:
        for folder, _dirs, names in os.walk(root):
            for name in names:
                path = Path(folder, name)
                mode = path.lstat().st_mode
                if stat.S_ISREG(mode) and stat.S_IMODE(mode) & 0o7111:
                    path.chmod(stat.S_IMODE(mode) & 0o666)
    except OSError as exc:
        raise SandboxSetupError(f"cannot clear exec bits in quarantine: {exc}") from None


def _read_cid(path: Path) -> str:
    try:
        cid = path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""
    return cid if re.fullmatch(r"[0-9a-f]{64}", cid) else ""


def _parse_result(done: Completed) -> TaskOutput:
    if done.returncode != 0:
        tail = done.stderr.strip().splitlines()[-1:] or [""]
        return TaskOutput(None, f"worker exited with {done.returncode}: {tail[0][:300]}")
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    if not lines:
        return TaskOutput(None, "worker printed no result")
    try:
        result = json.loads(lines[-1])
    except json.JSONDecodeError:
        return TaskOutput(None, "worker result is not JSON")
    if not isinstance(result, dict):
        return TaskOutput(None, "worker result is not a JSON object")
    return TaskOutput(result)
