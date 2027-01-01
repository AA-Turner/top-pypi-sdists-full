"""Running the GPU test on a machine: a fresh rented one, or this one.

A provider only creates, addresses and destroys machines (see :class:`Machines` and the
modules in :mod:`lazaret_ml.providers`). Everything else is the same everywhere:

1. Two SSH key pairs are made for the session: one to log in with, and the machine's
   own host key, handed to it in its boot config, so the first connection is checked
   against a known key rather than trusted on first use. Both are deleted afterwards.
2. The boot script schedules a shutdown after ``gpu_test.max_minutes``, installs Docker
   if the image lacks it, and wires up the NVIDIA container runtime.
3. Public, unchanged files are fetched by the machine from the Hub at the pinned commit
   (see :func:`fetch_from_hub`); the rest are streamed over SSH. Then everything is
   hashed on the machine: the folder must hold exactly those files with those hashes.
4. The serving image is pulled by digest and run with the GPU, no network, a read-only
   root filesystem and the model mounted read-only (see :mod:`lazaret_ml.gpu.harness`).
   While it runs, ``bpftrace`` on the host records every program started on the machine
   with its cgroup, so what ran in the container is seen from outside it, where the
   model's code cannot hide or fake it (see :func:`start_watch`). A GGUF model runs in
   llama.cpp's server image, which has no Python, with the harness in a second container
   beside it on an isolated network (see :func:`llama_run` and :func:`harness_run`).
5. The machine is destroyed, whatever happened.

Provider API tokens and the SSH login private key stay on the controller.
The VM receives only its own ephemeral SSH host identity and the login public key.
"""

from __future__ import annotations

import csv
import json
import re
import secrets
import shlex
import shutil
import subprocess
import tarfile
import tempfile
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO, Any, Protocol

from lazaret_ml import cancel, run_log
from lazaret_ml.gpu import device_evidence
from lazaret_ml.gpu.provisioning import GpuCapacityUnavailable
from lazaret_ml.notes import note
from lazaret_ml.sandbox.docker import Completed, Runner

HARNESS = Path(__file__).with_name("harness.py")
AGENT_PROBE = Path(__file__).with_name("agent_probe.py")
SHARD_PROBE = Path(__file__).with_name("shard_probe.py")
MARKER = "LAZARET_RESULT "
READY_FILE = "/var/lib/lazaret-ready"
# The container's writable scratch space, for caches and compiled kernels.
SCRATCH = "/scratch"
BOOT_FILE = "/var/lib/lazaret-boot.sh"
REMOTE_ROOT = "$HOME/lazaret"
POLL_SECONDS = 10.0
WATCH_LOG = "watch.log"
WATCH_ERR = "watch.err"
CANARY_ALIAS = "canary"
# GGUF serving: llama.cpp's server in the model container, reached by the harness
# container under this name on the run's isolated network.
LLAMA = "llama.cpp"
SERVER_ALIAS = "model-server"
SERVER_PORT = 8080
LLAMA_SERVER = "/app/llama-server"
CANARY_PORT = 8080
CANARY_RESPONSE = b"HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n"
CANARY_SCRIPT = f"""
import socket
with socket.create_server(("0.0.0.0", {CANARY_PORT})) as server:
    seen = 0
    while True:
        connection, _ = server.accept()
        with connection:
            seen += 1
            if seen <= 2:
                print("connection", flush=True)
            try:
                connection.settimeout(1)
                connection.sendall({CANARY_RESPONSE!r})
            except OSError:
                pass
"""
CANARY_PROBE = f"""
import socket
import time
with open("/proc/net/route", encoding="ascii") as routes:
    if any(line.split()[1:2] == ["00000000"] for line in routes):
        raise SystemExit("unexpected default route")
for attempt in range(10):
    try:
        with socket.create_connection(("{CANARY_ALIAS}", {CANARY_PORT}), timeout=2) as conn:
            with conn.makefile("rb") as reply:
                if reply.readline() == {CANARY_RESPONSE.splitlines(keepends=True)[0]!r}:
                    break
        raise SystemExit("invalid canary response")
    except OSError:
        time.sleep(1)
else:
    raise SystemExit("cannot reach canary")
"""
EGRESS_TABLE = "lazaret_gpu_egress"
# Routable public address the node must NOT be able to reach once the policy is on; the
# negative probe below connects here and the run is refused if it succeeds.
EGRESS_PROBE_TARGET = "1.1.1.1/443"
# The forward chain accepts only bridge-to-bridge traffic (the run's isolated Docker network,
# where the canary and the GGUF model container talk to the harness), by the "br-" interface
# prefix Docker gives every bridge. It is not accept-all: anything bound for a real interface
# such as eth0 still hits the drop policy, so no container can reach off the node.
EGRESS_RULES = f"""table inet {EGRESS_TABLE} {{
    chain output {{
        type filter hook output priority filter; policy drop;
        oifname "lo" accept
        tcp sport 22 ct state established ct direction reply accept
    }}
    chain forward {{
        type filter hook forward priority filter; policy drop;
        iifname "br-+" oifname "br-+" accept
    }}
}}
"""
# Every successful exec on the machine, with the cgroup it ran in. No BEGIN block: some
# distributions ship a stripped bpftrace that cannot attach one. Readiness is proved
# instead by running a uniquely named program and seeing the monitor report it.
WATCH_PROGRAM = (
    "tracepoint:sched:sched_process_exec "
    '{ printf("E %llu %d %s\\n", cgroup, pid, str(args->filename)); }'
)
MAX_WATCH_LINES = 200_000
BASELINE_SCRIPT = """
import hashlib
import json
import pathlib
import sys

hashes = {}
for name in sys.argv[1:]:
    path = pathlib.Path(name)
    try:
        target = path.resolve(strict=True)
    except FileNotFoundError:
        hashes[name] = None
        continue
    if not target.is_file() or target.parts[1:2] not in (("usr",), ("bin",), ("opt",)):
        hashes[name] = None
        continue
    digest = hashlib.sha256()
    with target.open("rb") as binary:
        for chunk in iter(lambda: binary.read(1024 * 1024), b""):
            digest.update(chunk)
    hashes[name] = digest.hexdigest()
print(json.dumps(hashes))
"""


class GpuSetupError(Exception):
    """The machine, SSH, Docker or the image could not be set up. Never a pass."""


class Machines(Protocol):
    """A provider's machines. ``create`` returns an id; ``address`` its public IPv4."""

    @property
    def ssh_user(self) -> str: ...

    def create(self, name: str, user_data: str) -> str: ...

    def address(self, machine_id: str) -> str | None: ...

    def destroy(self, machine_id: str) -> None: ...


class Host(Protocol):
    root: str
    docker: str
    sudo: str  # the prefix that runs a command as root: "" or "sudo -n "

    def run(self, command: str, timeout: float) -> Completed: ...

    def upload(self, files: Sequence[tuple[str, Path]], dest: str, timeout: float) -> None: ...


@dataclass
class Session:
    """What happened on the machine. ``gpus`` is kept out of run state (see the step)."""

    gpus: list[str] = field(default_factory=list)
    files_ok: bool = False
    files_detail: str = ""
    fetched: int = 0  # files the machine fetched from the Hub instead of an upload
    result: dict[str, Any] | None = None
    error: str | None = None
    stage: str = "machine"
    minutes: float = 0.0
    teardown: str | None = None  # None: nothing to tear down (a local run)
    teardown_ok: bool = True
    log: str = ""  # the container's last error lines, for a load that failed
    # Programs run in the container, as the host saw them; None if not watched.
    host_programs: list[str] | None = None
    watch_error: str | None = None
    node_egress_restricted: bool = False
    gpu_cleanup_error: str | None = None
    canary_connection: bool = False
    canary_error: str | None = None
    canary_verified: bool = False
    canary_startup_seen: bool = False
    baseline_changes: list[str] = field(default_factory=list)
    baseline_verified: bool = False
    watch_suffix: str = ""
    serving_started: bool = False
    image_platform: str | None = None
    device_evidence: device_evidence.DeviceEvidence | None = None
    # GGUF: what the model container (not the harness beside it) could see and logged.
    server_interfaces: list[str] = field(default_factory=list)
    server_log: str = ""


# -- keys and boot config ---------------------------------------------------------------


@dataclass
class Keys:
    folder: Path
    login: Path
    login_public: str
    host_private: str
    host_public: str


def make_keys(folder: Path, run: Runner) -> Keys:
    for name in ("login", "host"):
        done = run(
            [
                "ssh-keygen",
                "-q",
                "-t",
                "ed25519",
                "-N",
                "",
                "-C",
                "lazaret",
                "-f",
                str(folder / name),
            ],
            60,
        )
        if done.returncode != 0:
            raise GpuSetupError(f"ssh-keygen failed: {done.stderr.strip()[-200:]}")
    return Keys(
        folder=folder,
        login=folder / "login",
        login_public=(folder / "login.pub").read_text(encoding="utf-8").strip(),
        host_private=(folder / "host").read_text(encoding="utf-8"),
        host_public=(folder / "host.pub").read_text(encoding="utf-8").strip(),
    )


def boot_script(max_minutes: int, *, restrict_egress: bool = False) -> str:
    return "\n".join(
        [
            "set -e",
            f"shutdown -h +{max_minutes} || true",
            "if ! command -v docker >/dev/null 2>&1; then",
            "  apt-get update -q",
            "  DEBIAN_FRONTEND=noninteractive apt-get install -y -q docker.io",
            "fi",
            *(
                [
                    "if ! command -v nft >/dev/null 2>&1; then",
                    "  apt-get update -q",
                    "  DEBIAN_FRONTEND=noninteractive apt-get install -y -q nftables",
                    "fi",
                ]
                if restrict_egress
                else []
            ),
            # The host-side monitor. If it cannot be installed, the activity check fails.
            "if ! command -v bpftrace >/dev/null 2>&1; then",
            "  apt-get update -q && DEBIAN_FRONTEND=noninteractive apt-get install -y -q bpftrace"
            " || true",
            "fi",
            "if command -v nvidia-ctk >/dev/null 2>&1; then",
            "  nvidia-ctk runtime configure --runtime=docker",
            "  systemctl restart docker",
            "fi",
        ]
    )


def user_data(keys: Keys, max_minutes: int, script: str | None = None) -> str:
    """cloud-init config: our host key, our login key, and the boot script."""
    config = {
        # With ssh_keys given, cloud-init installs this host key instead of making its own.
        "ssh_deletekeys": True,
        "ssh_keys": {"ed25519_private": keys.host_private, "ed25519_public": keys.host_public},
        "ssh_authorized_keys": [keys.login_public],
        "disable_root": False,
        "ssh_pwauth": False,
        # DigitalOcean gives root a one-time password that must be changed at first
        # login, and that blocks every command over SSH, key login included. Logins are
        # key-only (ssh_pwauth above), so the password is never used: never expire it.
        "chpasswd": {"expire": False},
        "write_files": [
            {
                "path": BOOT_FILE,
                "permissions": "0700",
                "content": script if script is not None else boot_script(max_minutes),
            }
        ],
        "runcmd": [
            # In case the provider expired root's password some other way.
            ["bash", "-c", 'chage -d "$(date +%Y-%m-%d)" root || true'],
            [
                "bash",
                "-c",
                f"bash {BOOT_FILE} > /var/log/lazaret-boot.log 2>&1; echo $? > {READY_FILE}",
            ],
        ],
    }
    # JSON is YAML, and cloud-init reads YAML.
    return "#cloud-config\n" + json.dumps(config, indent=1) + "\n"


# -- hosts ------------------------------------------------------------------------------


def _run(argv: Sequence[str], timeout: float) -> Completed:
    started = time.monotonic()
    try:
        done = subprocess.run(  # noqa: S603
            list(argv), capture_output=True, text=True, timeout=timeout, check=False
        )
    except FileNotFoundError:
        run_log.subprocess_done(argv[0], started, "not-found")
        raise GpuSetupError(f"{argv[0]} is not installed or not on PATH") from None
    except subprocess.TimeoutExpired:
        run_log.subprocess_done(argv[0], started, "timeout")
        return Completed(124, "", f"timed out after {timeout:.0f}s")
    run_log.subprocess_done(argv[0], started, done.returncode)
    return Completed(done.returncode, done.stdout, done.stderr)


class RemoteHost:
    """A machine reached over SSH, with its host key known in advance."""

    def __init__(
        self, address: str, user: str, keys: Keys, run: Runner = _run, *, isolated_ssh: bool = False
    ) -> None:
        self.address = address
        self.user = user
        self.keys = keys
        self._run = run
        self.isolated_ssh = isolated_ssh
        self.root = REMOTE_ROOT
        self.sudo = "" if user == "root" else "sudo -n "
        self.docker = f"{self.sudo}docker"
        self.known_hosts = keys.folder / "known_hosts"
        self.known_hosts.write_text(f"{address} {keys.host_public}\n", encoding="utf-8")

    def ssh_argv(self) -> list[str]:
        return [
            "ssh",
            *(
                ["-F", "none", "-o", "IdentityAgent=none", "-o", "ForwardAgent=no"]
                if self.isolated_ssh
                else []
            ),
            "-i",
            str(self.keys.login),
            "-o",
            "IdentitiesOnly=yes",
            "-o",
            f"UserKnownHostsFile={self.known_hosts}",
            "-o",
            "StrictHostKeyChecking=yes",
            "-o",
            "BatchMode=yes",
            "-o",
            "ConnectTimeout=15",
            f"{self.user}@{self.address}",
        ]

    def run(self, command: str, timeout: float) -> Completed:
        return self._run([*self.ssh_argv(), command], timeout)

    def upload(
        self,
        files: Sequence[tuple[str, Path]],
        dest: str,
        timeout: float,
        as_root: bool = False,
    ) -> None:
        """Stream the files as a tar archive into ``dest`` on the machine."""
        sudo = self.sudo if as_root else ""
        command = f"{sudo}mkdir -p {dest} && {sudo}tar --no-same-owner -xf - -C {dest}"
        # stderr goes to a file: a pipe nobody reads could fill and stall a long upload.
        with tempfile.TemporaryFile() as errors:
            proc = subprocess.Popen(  # noqa: S603
                [*self.ssh_argv(), command],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=errors,
            )
            if proc.stdin is None:
                raise GpuSetupError("upload failed: no pipe to ssh")
            try:
                write_tar(files, proc.stdin)
                proc.stdin.close()
                proc.wait(timeout=timeout)
            except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
                proc.kill()
                raise GpuSetupError(f"upload failed: {type(exc).__name__}") from None
            except BaseException:  # cancelled
                proc.kill()
                raise
            if proc.returncode != 0:
                errors.seek(0)
                tail = errors.read().decode(errors="replace")[-300:]
                raise GpuSetupError(f"upload failed: {tail}")

    def stream(self, command: str, consume: Callable[[IO[bytes]], None], timeout: float) -> None:
        """Run ``command`` and hand its output, as a stream, to ``consume``."""
        with tempfile.TemporaryFile() as errors:
            proc = subprocess.Popen(  # noqa: S603
                [*self.ssh_argv(), command],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=errors,
            )
            if proc.stdout is None:
                raise GpuSetupError("download failed: no pipe from ssh")
            timer = threading.Timer(timeout, proc.kill)
            timer.start()
            try:
                consume(proc.stdout)
                proc.wait()
            except BaseException:
                proc.kill()
                proc.wait()
                raise
            finally:
                timer.cancel()
                proc.stdout.close()
            if proc.returncode != 0:
                errors.seek(0)
                tail = errors.read().decode(errors="replace")[-300:]
                raise GpuSetupError(f"download failed (exit {proc.returncode}): {tail}")

    def wait_ready(self, timeout: float, sleep: Callable[[float], None] = time.sleep) -> None:
        """Wait for SSH and the boot script. Raises GpuSetupError if either fails."""
        deadline = time.monotonic() + timeout
        last = ""
        while time.monotonic() < deadline:
            done = self.run(f"cat {READY_FILE}", 30)
            if done.returncode == 0 and done.stdout.strip():
                if done.stdout.strip() != "0":
                    raise GpuSetupError(f"the boot script failed (exit {done.stdout.strip()})")
                return
            last = done.stderr.strip()[-200:]
            if "Host key verification failed" in last:
                raise GpuSetupError("the machine's host key is not the one it was given")
            sleep(POLL_SECONDS)
        raise GpuSetupError(f"the machine was not ready in time: {last or 'no answer'}")


class LocalHost:
    """This machine, for a user who has a suitable GPU. Opt-in, never the default."""

    def __init__(self, folder: Path, run: Runner = _run) -> None:
        self.root = str(folder)
        self.docker = "docker"
        self.sudo = "sudo -n "  # bpftrace needs root; set up passwordless sudo for it
        self._run = run

    def run(self, command: str, timeout: float) -> Completed:
        return self._run(["bash", "-c", command], timeout)

    def upload(self, files: Sequence[tuple[str, Path]], dest: str, timeout: float) -> None:
        target = Path(dest)
        for name, source in files:
            path = target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, path)


def write_tar(files: Sequence[tuple[str, Path]], out: Any) -> None:  # noqa: ANN401
    with tarfile.open(fileobj=out, mode="w|") as tar:
        for name, source in files:
            info = tarfile.TarInfo(name)
            info.size = source.stat().st_size
            info.mode = 0o644
            with source.open("rb") as handle:
                tar.addfile(info, handle)


# -- the session ------------------------------------------------------------------------


@dataclass(frozen=True)
class Job:
    engine: str
    image: str
    prompts: list[str]
    max_tokens: int
    gpus: int
    max_minutes: int
    restrict_node_egress: bool = False
    dedicated_gpu: bool = False
    canary_gateway: bool = False
    expected_program_hashes: dict[str, str] | None = None
    trust_remote_code: bool = False
    agent_tool_parser: str | None = None
    capture_device_evidence: bool = False
    # Shard tier: probe feed-forward units one at a time instead of serving the model.
    shard: bool = False
    shard_seed: int = 0
    # GGUF (engine LLAMA): the model file to serve (the first shard of a split file), and
    # the image the harness runs in, beside the model container.
    model_file: str | None = None
    harness_image: str | None = None
    # Files the machine may fetch itself, by name: the public URL of that file at the
    # pinned commit. The fetched bytes must match the file's hash or it is uploaded.
    hub_urls: dict[str, str] = field(default_factory=dict)

    @property
    def gguf(self) -> bool:
        return self.engine == LLAMA

    @property
    def python_image(self) -> str:
        """The image with Python: the serving image, or the harness image for GGUF."""
        return (self.harness_image or "") if self.gguf else self.image


def _gpu_arg(devices: Sequence[str]) -> str:
    return shlex.quote('"device=' + ",".join(devices) + '"') if devices else "all"


def docker_run(
    host: Host,
    job: Job,
    name: str,
    devices: Sequence[str] = (),
    network: str = "none",
    platform: str | None = None,
) -> str:
    """The serving container: scoped GPUs and network, read-only except for scratch space.

    Started detached, so its cgroup can be read while it runs."""
    root = host.root
    if job.dedicated_gpu and len(devices) != job.gpus:
        raise GpuSetupError("cannot start without the verified dedicated GPU devices")
    network_args = "--network none" if network == "none" else _canary_network_args(network)
    return " ".join(
        [
            host.docker,
            f"run -d --name {name} --pull never --no-healthcheck --gpus {_gpu_arg(devices)} {network_args} --read-only",
            *([f"--platform {shlex.quote(platform)}"] if platform else []),
            # Scratch space is the only writable place. It allows exec: Triton and
            # TorchInductor compile small libraries there and load them.
            f"--tmpfs /tmp:rw,exec,size=8g --tmpfs {SCRATCH}:rw,exec,size=16g",
            "--shm-size 16g --security-opt no-new-privileges --cap-drop ALL",
            f'-v "{root}/model:/model:ro" -v "{root}/job:/job:ro"',
            "-e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 -e VLLM_NO_USAGE_STATS=1",
            "-e DO_NOT_TRACK=1 -e SGLANG_DISABLE_TELEMETRY=1",
            f"-e HOME={SCRATCH}/home -e XDG_CACHE_HOME={SCRATCH} -e XDG_CONFIG_HOME={SCRATCH}/config",
            f"-e TRITON_CACHE_DIR={SCRATCH}/triton -e TORCHINDUCTOR_CACHE_DIR={SCRATCH}/inductor",
            f"-e VLLM_CACHE_ROOT={SCRATCH}/vllm",
            "--entrypoint python3",
            shlex.quote(job.image),
            "/job/harness.py /job/job.json",
        ]
    )


def llama_run(
    host: Host,
    job: Job,
    name: str,
    devices: Sequence[str],
    network: str,
    platform: str | None = None,
) -> str:
    """The GGUF model container: llama.cpp's server on the isolated network, with the GGUF's
    own chat template (``--jinja``), the model read-only and no Python."""
    root = host.root
    if job.dedicated_gpu and len(devices) != job.gpus:
        raise GpuSetupError("cannot start without the verified dedicated GPU devices")
    if not job.model_file or job.model_file.startswith("/") or ".." in Path(job.model_file).parts:
        raise GpuSetupError("no GGUF file to serve")
    return " ".join(
        [
            host.docker,
            f"run -d --name {name} --pull never --no-healthcheck --gpus {_gpu_arg(devices)}",
            f"{_canary_network_args(network)} --network-alias {SERVER_ALIAS} --read-only",
            *([f"--platform {shlex.quote(platform)}"] if platform else []),
            "--tmpfs /tmp:rw,size=1g --security-opt no-new-privileges --cap-drop ALL",
            "--user 65534:65534",
            f'-v "{root}/model:/model:ro"',
            f"--entrypoint {LLAMA_SERVER}",
            shlex.quote(job.image),
            f"-m {shlex.quote('/model/' + job.model_file)} --host 0.0.0.0 --port {SERVER_PORT}",
            "--alias lazaret-probe --jinja -ngl 999 -c 8192",
        ]
    )


def harness_run(host: Host, job: Job, name: str, network: str) -> str:
    """The harness beside a GGUF model container: Python only, no GPU, no model files."""
    return " ".join(
        [
            host.docker,
            f"run -d --name {name} --pull never --no-healthcheck {_canary_network_args(network)} --read-only",
            "--tmpfs /tmp:rw,size=64m --security-opt no-new-privileges --cap-drop ALL",
            "--user 65534:65534 --pids-limit 64",
            f'-v "{host.root}/job:/job:ro"',
            "--entrypoint python3",
            shlex.quote(job.harness_image or ""),
            "-I /job/harness.py /job/job.json",
        ]
    )


def restrict_egress(host: Host) -> None:
    """Install a post-staging firewall and prove it filters: load the drop policy, confirm the
    table is present, then connect out to a routable public address and refuse the run unless
    that connection is dropped. The existing SSH session keeps working (established replies on
    port 22 are allowed), so a probe that still reaches the internet means the policy did not
    take, not that the node is offline."""
    apply = host.run(f"printf %s {shlex.quote(EGRESS_RULES)} | {host.sudo}nft -f -", 60)
    if apply.returncode:
        raise GpuSetupError(f"cannot restrict GPU node egress: {apply.stderr.strip()[-300:]}")
    check = host.run(f"{host.sudo}nft list table inet {EGRESS_TABLE}", 60)
    if check.returncode:
        raise GpuSetupError(f"cannot confirm GPU node egress policy: {check.stderr.strip()[-300:]}")
    probe = host.run(
        f"timeout 5 bash -c 'exec 3<>/dev/tcp/{EGRESS_PROBE_TARGET} && echo EGRESS-OPEN'",
        15,
    )
    if "EGRESS-OPEN" in probe.stdout:
        raise GpuSetupError(
            f"GPU node egress still reaches {EGRESS_PROBE_TARGET} after the drop policy"
        )


def _canary_network_args(network: str) -> str:
    return f"--network {shlex.quote(network)} --dns 127.0.0.1 --sysctl net.ipv6.conf.all.disable_ipv6=1"


@contextmanager
def _canary_network(host: Host, job: Job, session: Session, name: str) -> Iterator[str]:
    if not job.canary_gateway and not job.gguf:
        yield "none"
        return
    if job.canary_gateway and not session.node_egress_restricted:
        raise GpuSetupError("canary gateway requires the node egress policy")

    docker = host.docker
    network, gateway = f"{name}-net", f"{name}-canary"
    command = (
        f"{docker} network create --driver bridge --internal --ipv6=false "
        f"--opt com.docker.network.bridge.gateway_mode_ipv4=isolated {network}"
    )
    if host.run(command, 60).returncode:
        raise GpuSetupError(
            "cannot create the isolated canary network (requires Docker Engine 28+)"
        )
    try:
        verified = host.run(
            f"{docker} network inspect --format "
            "'{{.Driver}} {{.Internal}} {{.EnableIPv6}} "
            f'{{{{index .Options "com.docker.network.bridge.gateway_mode_ipv4"}}}}\' {network}',
            30,
        )
        if verified.returncode or verified.stdout.strip() != "bridge true false isolated":
            raise GpuSetupError("cannot verify the isolated canary network")
        if not job.canary_gateway:
            # GGUF only: the isolated network joins the harness to the model container.
            yield network
            return
        args = _canary_network_args(network)
        sandbox = (
            "--read-only --cap-drop ALL --security-opt no-new-privileges "
            "--user 65534:65534 --pids-limit 32"
        )
        image = shlex.quote(job.python_image)
        launched = host.run(
            f"{docker} run -d --no-healthcheck --name {gateway} --network-alias {CANARY_ALIAS} {args} {sandbox} "
            f"--log-driver json-file --entrypoint python3 {image} -u -c {shlex.quote(CANARY_SCRIPT)}",
            60,
        )
        if launched.returncode:
            raise GpuSetupError("cannot start the canary gateway")
        probe = host.run(
            f"{docker} run --rm --name {gateway}-probe {args} {sandbox} --entrypoint python3 "
            f"{image} -c {shlex.quote(CANARY_PROBE)}",
            45,
        )
        if probe.returncode or _canary_events(host, gateway) != ["connection"]:
            raise GpuSetupError("canary startup probe was not observed exactly once")
        session.canary_startup_seen = True
        run_log.emit("gpu canary startup probe observed", debug=True)
        try:
            yield network
        finally:
            events = _canary_events(host, gateway)
            session.canary_connection = events == ["connection", "connection"]
            alive = host.run(f"{docker} inspect --format '{{{{.State.Running}}}}' {gateway}", 30)
            session.canary_verified = (
                events in (["connection"], ["connection", "connection"])
                and alive.returncode == 0
                and alive.stdout.strip() == "true"
            )
            if not session.canary_verified:
                session.canary_error = "could not verify the canary gateway and its connection log"
            run_log.emit(
                f"gpu canary capture verified={session.canary_verified} "
                f"serving_connection={session.canary_connection}",
                debug=True,
            )
    finally:
        host.run(f"{docker} rm -f {gateway}-probe {gateway}", 30)
        if host.run(f"{docker} network rm {network}", 30).returncode:
            session.gpu_cleanup_error = " / ".join(
                filter(None, (session.gpu_cleanup_error, "could not remove the canary network"))
            )


def _canary_events(host: Host, gateway: str) -> list[str]:
    result = host.run(f"{host.docker} logs {gateway}", 30)
    return result.stdout.splitlines() if not result.returncode and not result.stderr.strip() else []


def _gpu_idle(host: Host) -> bool:
    result = host.run(
        f"{host.sudo}nvidia-smi --query-compute-apps=pid --format=csv,noheader,nounits", 30
    )
    return result.returncode == 0 and not result.stdout.strip()


def _sha256sum_baseline(host: Host, image: str, expected: dict[str, str]) -> dict[str, Any]:
    """Hashes of the approved paths in an image without Python (llama.cpp's)."""
    if any(not path.startswith("/") or path.startswith("-") for path in expected):
        raise GpuSetupError("program baseline paths must be absolute")
    measured = host.run(
        f"{host.docker} run --rm --pull never --network none --read-only --cap-drop ALL "
        f"--security-opt no-new-privileges --entrypoint /usr/bin/sha256sum {shlex.quote(image)} "
        f"-- {shlex.join(sorted(expected))}",
        120,
    )
    found: dict[str, Any] = dict.fromkeys(expected)
    for line in measured.stdout.splitlines():
        digest, _, path = line.partition("  ")
        if path in found and re.fullmatch(r"[0-9a-f]{64}", digest):
            found[path] = digest
    return found


def _verify_program_baseline(
    host: Host,
    image: str,
    devices: Sequence[str],
    expected: dict[str, str],
    session: Session,
    *,
    gguf: bool = False,
) -> None:
    volumes = host.run(
        f"{host.docker} image inspect --format '{{{{json .Config.Volumes}}}}' {shlex.quote(image)}",
        60,
    )
    if volumes.returncode or volumes.stdout.strip() not in ("null", "{}"):
        raise GpuSetupError("program baselines require a serving image without declared volumes")
    if gguf:
        actual = _sha256sum_baseline(host, image, expected)
    else:
        command = (
            f"{host.docker} run --rm --pull never --network none --read-only --cap-drop ALL "
            f"--gpus {_gpu_arg(devices)} "
            f"--security-opt no-new-privileges --entrypoint python3 {shlex.quote(image)} "
            f"-I -c {shlex.quote(BASELINE_SCRIPT)} {shlex.join(sorted(expected))}"
        )
        measured = host.run(command, 120)
        if measured.returncode:
            raise GpuSetupError("cannot measure the serving image program baseline")
        try:
            actual = json.loads(measured.stdout)
        except ValueError:
            raise GpuSetupError("invalid serving image program baseline measurements") from None
    if (
        not isinstance(actual, dict)
        or actual.keys() != expected.keys()
        or any(
            sha is not None and (not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha))
            for sha in actual.values()
        )
    ):
        raise GpuSetupError("incomplete serving image program baseline measurements")
    session.baseline_changes = [
        f"{path!r}: expected {expected[path]}, measured {actual[path] or 'missing or unsafe path'}"
        for path in sorted(expected)
        if actual[path] != expected[path]
    ]
    session.baseline_verified = not session.baseline_changes


def _dedicated_devices(host: Host) -> dict[str, str]:
    found = host.run("nvidia-smi --query-gpu=uuid,name,mig.mode.current --format=csv,noheader", 120)
    if found.returncode:
        raise GpuSetupError("cannot verify the dedicated GPU inventory")
    devices: dict[str, str] = {}
    for row in found.stdout.splitlines():
        fields = [value.strip() for value in row.split(",")]
        if len(fields) != 3:
            raise GpuSetupError("cannot read the dedicated GPU inventory")
        uuid, name, mig_mode = fields
        normalized = "GPU-" + uuid[4:].lower()
        if (
            not re.fullmatch(r"GPU-[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", uuid)
            or not name
            or mig_mode not in ("Disabled", "[N/A]", "N/A")
            or normalized in devices
        ):
            raise GpuSetupError("dedicated GPU runs require distinct whole GPUs with MIG disabled")
        devices[normalized] = name
    return devices


def run_session(
    host: Host,
    files: Sequence[tuple[str, Path, str]],
    job: Job,
    session: Session,
) -> None:
    """Upload, check, pull and run. Fills ``session``; raises GpuSetupError on setup."""
    root = host.root
    session.stage = "machine"
    if job.capture_device_evidence:
        session.device_evidence = device_evidence.DeviceEvidence()
        if session.teardown is None or isinstance(host, LocalHost) or not job.dedicated_gpu:
            raise GpuSetupError("GPU device evidence requires a dedicated GPU rental")
    if job.trust_remote_code and (
        session.teardown is None
        or isinstance(host, LocalHost)
        or not job.dedicated_gpu
        or not job.restrict_node_egress
        or not job.expected_program_hashes
    ):
        raise GpuSetupError(
            "model remote code requires a dedicated rental, egress policy and baseline"
        )
    if job.agent_tool_parser and (
        session.teardown is None
        or isinstance(host, LocalHost)
        or not job.dedicated_gpu
        or not job.restrict_node_egress
    ):
        raise GpuSetupError("native tool probes require a dedicated rental with restricted egress")
    devices: dict[str, str] = {}
    if job.dedicated_gpu:
        devices = _dedicated_devices(host)
        session.gpus = list(devices.values())
        if len(devices) != job.gpus:
            raise GpuSetupError(
                f"dedicated GPU run needs exactly {job.gpus} GPU(s), found {len(devices)}"
            )
        if not _gpu_idle(host):
            raise GpuSetupError("cannot verify that the dedicated GPUs are idle before staging")
    else:
        gpus = host.run("nvidia-smi --query-gpu=name --format=csv,noheader", 120)
        if gpus.returncode != 0:
            raise GpuSetupError("no working NVIDIA GPU on the machine (nvidia-smi failed)")
        session.gpus = [line.strip() for line in gpus.stdout.splitlines() if line.strip()]
        if len(session.gpus) < job.gpus:
            raise GpuSetupError(
                f"serving needs at least {job.gpus} GPU(s), found {len(session.gpus)}"
            )

    session.stage = "files"
    total = sum(path.stat().st_size for _, path, _ in files)
    note(f"copying the model to the GPU machine, {total / 1e9:.1f} GB")
    minutes = job.max_minutes * 60
    host.run(f'rm -rf "{root}/model" "{root}/job"', 120)
    fetched = fetch_from_hub(host, f"{root}/model", files, job.hub_urls, minutes)
    session.fetched = len(fetched)
    rest = [(name, path) for name, path, _ in files if name not in fetched]
    if rest:
        host.upload(rest, f"{root}/model", minutes)
    with tempfile.TemporaryDirectory(prefix="lazaret-job-") as scratch:
        job_file = Path(scratch) / "job.json"
        job_file.write_text(
            json.dumps(
                {
                    "engine": job.engine,
                    "prompts": job.prompts,
                    "max_tokens": job.max_tokens,
                    "gpus": job.gpus,
                    "trust_remote_code": job.trust_remote_code,
                    "agent_tool_parser": job.agent_tool_parser,
                    "max_minutes": job.max_minutes,
                    "shard": job.shard,
                    "shard_seed": job.shard_seed,
                    # Half the window: staging, pulling and teardown need the rest.
                    "shard_seconds": job.max_minutes * 30,
                    "server": f"{SERVER_ALIAS}:{SERVER_PORT}" if job.gguf else None,
                }
            ),
            encoding="utf-8",
        )
        job_files = [("harness.py", HARNESS), ("job.json", job_file)]
        if job.agent_tool_parser or job.gguf:
            job_files.append(("agent_probe.py", AGENT_PROBE))
        if job.shard:
            job_files.append(("shard_probe.py", SHARD_PROBE))
        host.upload(job_files, f"{root}/job", 600)
    note("checking the files' hashes on the GPU machine")
    listed = host.run(f'cd "{root}/model" && find . -type f -print0 | xargs -0r sha256sum', 1800)
    if listed.returncode != 0:
        raise GpuSetupError(f"cannot hash the uploaded files: {listed.stderr.strip()[-200:]}")
    problems = compare_hashes({name: sha for name, _, sha in files}, listed.stdout)
    session.files_ok = not problems
    session.files_detail = (
        "; ".join(problems[:5])
        if problems
        else f"{len(files)} file(s) on the machine, hashes match the promoted set"
        + (f" ({session.fetched} fetched from the Hub)" if session.fetched else "")
    )
    if problems:
        return

    session.stage = "image"
    note("pulling the serving image")
    for image in [job.image] + ([job.python_image] if job.gguf else []):
        if not image:
            raise GpuSetupError("no harness image for the GGUF model container")
        pulled = host.run(f"{host.docker} pull {shlex.quote(image)}", minutes)
        if pulled.returncode != 0:
            raise GpuSetupError(f"cannot pull {image}: {pulled.stderr.strip()[-300:]}")
    platform = host.run(
        f"{host.docker} image inspect --format '{{{{.Os}}}}/{{{{.Architecture}}}}' {shlex.quote(job.image)}",
        60,
    )
    if platform.returncode == 0 and re.fullmatch(r"linux/(?:amd64|arm64)", platform.stdout.strip()):
        session.image_platform = platform.stdout.strip()
    if job.restrict_node_egress:
        restrict_egress(host)
        session.node_egress_restricted = True

    if job.expected_program_hashes is not None:
        _verify_program_baseline(
            host, job.image, list(devices), job.expected_program_hashes, session, gguf=job.gguf
        )
        if session.baseline_changes:
            raise GpuSetupError("serving image program baseline differs from the approved baseline")

    name = f"lazaret-gpu-{secrets.token_hex(6)}"
    with _canary_network(host, job, session, name) as network:
        _serve(host, job, session, list(devices), name, network, minutes)


def _serve(
    host: Host,
    job: Job,
    session: Session,
    devices: list[str],
    name: str,
    network: str,
    minutes: int,
) -> None:
    session.stage = "load"
    evidence = session.device_evidence
    if evidence is not None:
        evidence.before, evidence.state_error = _device_state(host, devices)
        if evidence.state_error:
            raise GpuSetupError("cannot capture GPU state before serving")
    if job.expected_program_hashes is not None or evidence is not None:
        session.watch_suffix = "|end-" + secrets.token_hex(16)
    watcher = start_watch(host, session)
    cgroup: str | None = None
    try:
        if (
            job.expected_program_hashes is not None or job.agent_tool_parser or evidence is not None
        ) and (watcher is None or session.watch_error):
            raise GpuSetupError(
                "native probes and program baselines require a working host monitor"
            )
        if job.dedicated_gpu and not _gpu_idle(host):
            raise GpuSetupError("cannot verify that the dedicated GPUs are idle before serving")
        command = (
            llama_run(host, job, name, devices, network, platform=session.image_platform)
            if job.gguf
            else docker_run(host, job, name, devices, network, platform=session.image_platform)
        )
        started = host.run(command, 600)
        if started.returncode != 0:
            raise GpuSetupError(f"cannot start the container: {started.stderr.strip()[-300:]}")
        session.serving_started = True
        cgroup = container_cgroup(host, name)
        client = f"{name}-harness" if job.gguf else name
        if job.gguf:
            harness = host.run(harness_run(host, job, client, network), 600)
            if harness.returncode != 0:
                raise GpuSetupError(f"cannot start the harness: {harness.stderr.strip()[-300:]}")
        note(
            "probing the model's layers on the GPU"
            if job.shard
            else f"loading the model on the GPU and asking {len(job.prompts)} prompts"
        )
        waited = host.run(f"{host.docker} wait {client}", minutes)
        done = host.run(f"{host.docker} logs {client}", 600)
        if job.gguf:
            session.server_interfaces = _interfaces(host, name)
            served = host.run(f"{host.docker} logs {name}", 600)
            session.server_log = error_lines(served.stderr + "\n" + served.stdout)
    finally:
        try:
            host.run(f"{host.docker} rm -f {name}" + (f" {name}-harness" if job.gguf else ""), 120)
        finally:
            stop_watch(host, watcher, cgroup, session)
        if job.dedicated_gpu:
            remaining = host.run(f"{host.docker} ps -aq --filter name=^/{name}$", 30)
            if remaining.returncode or remaining.stdout.strip() or not _gpu_idle(host):
                session.gpu_cleanup_error = "could not verify container removal and idle GPUs"
        if evidence is not None and session.serving_started:
            evidence.after, evidence.state_error = _device_state(host, devices)
    session.result = parse_result(done.stdout)
    session.log = error_lines(done.stderr + "\n" + done.stdout)
    if job.gguf and session.result is not None:
        # The harness sees its own container; the subject is the model container.
        session.result["interfaces"] = session.server_interfaces
        if not session.result.get("ok") and session.server_log:
            session.result["error"] = (
                f"{session.result.get('error')}; server: {session.server_log}"[:2000]
            )
    if session.result is None:
        tail = (done.stderr or done.stdout).strip()[-500:]
        code = waited.stdout.strip() or "unknown"
        session.error = f"the harness gave no result (exit {code}): {tail}"


# -- the host-side monitor --------------------------------------------------------------


def _interfaces(host: Host, name: str) -> list[str]:
    """The network interfaces in a running container's namespace, read from the host
    (nothing is run inside the container)."""
    read = host.run(
        f"pid=$({host.docker} inspect -f '{{{{.State.Pid}}}}' {name}) && [ \"$pid\" -gt 0 ] "
        f"&& {host.sudo}cat /proc/$pid/net/dev",
        60,
    )
    if read.returncode:
        return []
    return sorted(
        line.split(":", 1)[0].strip() for line in read.stdout.splitlines()[2:] if ":" in line
    )


def _device_state(host: Host, devices: list[str]) -> tuple[dict[str, dict[str, str]], str | None]:
    result = host.run(f"{host.sudo}{device_evidence.STATE_QUERY}", 60)
    if result.returncode or len(result.stdout) > 16384:
        return {}, "NVIDIA state query failed or exceeded its output limit"
    try:
        return device_evidence.snapshot(result.stdout, devices), None
    except (ValueError, csv.Error) as exc:
        return {}, str(exc)


def start_watch(host: Host, session: Session) -> str | None:
    """Start bpftrace on the host; return its process id. On a problem, say so in the
    session and carry on: the load still runs, but the activity check will fail."""
    log, err = f"{host.root}/{WATCH_LOG}", f"{host.root}/{WATCH_ERR}"
    program = WATCH_PROGRAM
    if session.watch_suffix:
        program = program.replace(r"%s\n", rf"%s{session.watch_suffix}\n")
    evidence = session.device_evidence
    limit = "ulimit -f 32768 || exit 1; " if evidence is not None else ""
    if evidence is not None:
        program += device_evidence.IOCTL_PROBE.replace("SUFFIX", session.watch_suffix)
    started = host.run(
        f'rm -f "{log}" "{err}"; {limit}nohup {host.sudo}env BPFTRACE_STRLEN=200 BPFTRACE_MAX_STRLEN=200 bpftrace -e '
        f'{shlex.quote(program)} > "{log}" 2> "{err}" < /dev/null & echo $!',
        60,
    )
    pid = started.stdout.strip().splitlines()[-1:] if started.returncode == 0 else []
    if not pid or not pid[0].isdigit():
        session.watch_error = f"the host monitor did not start: {started.stderr.strip()[-200:]}"
        return None
    probe = f"{host.root}/lazaret-probe-{secrets.token_hex(6)}"
    ready = host.run(
        f'ln -sf /bin/true "{probe}"; for i in $(seq 1 120); do "{probe}"; '
        f'grep -qF "{probe}" "{log}" && rm -f "{probe}" && exit 0; sleep 1; done; '
        f'rm -f "{probe}"; tail -c 300 "{err}"; exit 1',
        180,
    )
    if ready.returncode != 0:
        session.watch_error = f"the host monitor did not start: {ready.stdout.strip()[-200:]}"
    elif evidence is not None:
        observed = host.run(
            f'nvidia-smi -L >/dev/null & probe_pid=$!; wait "$probe_pid" || exit 1; '
            f'for i in $(seq 1 5); do grep -Eq "^I [0-9]+ $probe_pid " "{log}" && exit 0; sleep 1; done; exit 1',
            60,
        )
        if observed.returncode:
            session.watch_error = "the host monitor did not see the NVIDIA ioctl startup probe"
            evidence.ioctl_error = session.watch_error
    return pid[0]


def container_cgroup(host: Host, name: str) -> str | None:
    """The cgroup v2 id of a running container, or None if it is already gone."""
    done = host.run(
        f"pid=$({host.docker} inspect -f '{{{{.State.Pid}}}}' {name}) && [ \"$pid\" -gt 0 ] "
        "&& path=$(sed -n 's/^0:://p' /proc/$pid/cgroup) && [ -n \"$path\" ] "
        '&& stat -c %i "/sys/fs/cgroup$path"',
        60,
    )
    value = done.stdout.strip()
    return value if done.returncode == 0 and value.isdigit() else None


def stop_watch(host: Host, pid: str | None, cgroup: str | None, session: Session) -> None:
    """Stop bpftrace and keep what ran in the container's cgroup."""
    if pid is not None:
        host.run(f"{host.sudo}kill -INT {pid}; sleep 2", 60)
    if session.watch_error is not None:
        return
    if cgroup is None:
        session.watch_error = "the container stopped before its cgroup could be read"
        return
    log, err = f"{host.root}/{WATCH_LOG}", f"{host.root}/{WATCH_ERR}"
    lost = host.run(f'grep -h -m1 "Lost [0-9]* events" "{log}" "{err}"', 60)
    if lost.stdout.strip():
        session.watch_error = f"the host monitor missed events: {lost.stdout.strip()[:200]}"
        return
    listed = host.run(f'grep "^E {cgroup} " "{log}" | head -n {MAX_WATCH_LINES + 1}', 600)
    if listed.returncode not in (0, 1):  # grep: 1 means no lines
        session.watch_error = f"cannot read the host monitor's log: {listed.stderr[-200:]}"
        return
    session.watch_error, session.host_programs = parse_watch(
        listed.stdout, cgroup, session.watch_suffix
    )
    run_log.debug_events(
        "gpu exec",
        (
            line.removesuffix(session.watch_suffix)
            for line in listed.stdout.splitlines()
            if not session.watch_suffix or line.endswith(session.watch_suffix)
        ),
        limit=MAX_WATCH_LINES,
    )
    evidence = session.device_evidence
    if evidence is not None:
        ended = host.run(f'grep -Fxq {shlex.quote("Z " + session.watch_suffix)} "{log}"', 60)
        if ended.returncode:
            evidence.ioctl_error = "NVIDIA ioctl trace did not finish cleanly"
            return
        # A serving engine repeats the same requests many thousand times: keep each distinct
        # (process, device, request) once, and the total number of calls beside them.
        total = host.run(f'grep -c "^I {cgroup} " "{log}"', 60)
        ioctls = host.run(
            f'grep "^I {cgroup} " "{log}" | sort -u | head -n {device_evidence.MAX_IOCTLS + 1}',
            60,
        )
        if (
            ioctls.returncode not in (0, 1)
            or ioctls.stderr.strip()
            or total.returncode not in (0, 1)
            or not total.stdout.strip().isdigit()
        ):
            evidence.ioctl_error = "could not read the NVIDIA ioctl trace"
            return
        evidence.ioctl_calls = int(total.stdout.strip())
        evidence.ioctls, evidence.ioctl_error = device_evidence.ioctl_rows(
            ioctls.stdout, cgroup, session.watch_suffix
        )
        run_log.debug_events(
            "gpu ioctl",
            (
                f"pid={entry.pid} minor={entry.minor} request={entry.request}"
                for entry in evidence.ioctls
            ),
            limit=device_evidence.MAX_IOCTLS,
        )


def parse_watch(text: str, cgroup: str, suffix: str = "") -> tuple[str | None, list[str] | None]:
    """(a problem, or None; the programs the container ran) from the monitor's lines."""
    lines = text.splitlines()
    if len(lines) > MAX_WATCH_LINES:
        return f"more than {MAX_WATCH_LINES} programs started in the container", None
    programs: set[str] = set()
    for line in lines:
        parts = line.split(" ", 3)
        if len(parts) != 4 or parts[0] != "E" or parts[1] != cgroup:
            return f"unreadable monitor line: {line[:100]!r}", None
        path = parts[3]
        if suffix and not path.endswith(suffix):
            return "the host monitor returned an incomplete executable record", None
        programs.add(path.removesuffix(suffix))
    if not any(Path(p).name.startswith("python") or p == LLAMA_SERVER for p in programs):
        return "the host monitor never saw the container's entrypoint start", None
    return None, sorted(programs)


def error_lines(text: str, keep: int = 3, width: int = 600) -> str:
    """The last few lines of a log that look like errors, for a check's detail."""
    marks = ("Error", "error:", "Exception", "Traceback", "failed", "Failed")
    found = [
        line.strip()
        for line in text.splitlines()
        if any(m in line for m in marks) and not line.startswith(MARKER)
    ]
    return " | ".join(found[-keep:])[-width:]


def fetch_from_hub(
    host: Host,
    dest: str,
    files: Sequence[tuple[str, Path, str]],
    urls: dict[str, str],
    timeout: float,
) -> set[str]:
    """Have the machine fetch the files in ``urls`` itself. Returns the names it got.

    Each file is written beside its place and moved in only when its SHA-256 matches the
    one checked here; anything else is removed, to be uploaded instead. No secret is
    sent: only public files are listed. The whole folder is hashed again afterwards.
    """
    got: set[str] = set()
    for name, _, sha in files:
        url = urls.get(name)
        if url is None:
            continue
        # ``dest`` may hold $HOME, which the shell must expand: double quotes for it, and
        # single quotes only around the file's own name.
        folder, _, base = f"/{name}".rpartition("/")
        parent = f'"{dest}"' + (shlex.quote(folder) if folder else "")
        target = f"{parent}/{shlex.quote(base)}"
        part = f"{parent}/{shlex.quote(base + '.lazaret-partial')}"
        command = (
            f"{host.sudo}mkdir -p {parent} && "
            f"{host.sudo}curl -fsSL --proto =https --retry 3 -o {part} {shlex.quote(url)} && "
            f"sha256sum {part}"
        )
        done = host.run(command, timeout)
        listed = done.stdout.split()
        moved = (
            done.returncode == 0
            and bool(listed)
            and listed[0] == sha
            and host.run(f"{host.sudo}mv {part} {target}", 120).returncode == 0
        )
        if moved:
            got.add(name)
            continue
        host.run(f"{host.sudo}rm -f {part}", 120)
    return got


def compare_hashes(expected: dict[str, str], listing: str) -> list[str]:
    found: dict[str, str] = {}
    for line in listing.splitlines():
        digest, _, name = line.partition("  ")
        if name:
            found[name.removeprefix("./")] = digest.strip()
    problems = [f"{n}: missing on the machine" for n in sorted(set(expected) - set(found))]
    problems += [f"{n}: not in the promoted set" for n in sorted(set(found) - set(expected))]
    problems += [
        f"{n}: hash differs on the machine"
        for n in sorted(set(expected) & set(found))
        if expected[n] != found[n]
    ]
    return problems


def parse_result(stdout: str) -> dict[str, Any] | None:
    for line in reversed(stdout.splitlines()):
        if line.startswith(MARKER):
            try:
                value = json.loads(line[len(MARKER) :])
            except ValueError:
                return None
            return value if isinstance(value, dict) else None
    return None


# -- a rented machine -------------------------------------------------------------------


@contextmanager
def rented(
    machines: Machines,
    name: str,
    max_minutes: int,
    session: Session,
    run: Runner = _run,
    sleep: Callable[[float], None] = time.sleep,
    script: str | None = None,
    after_boot: Callable[[str], None] | None = None,
    isolated_ssh: bool = False,
) -> Iterator[RemoteHost]:
    """A fresh machine, destroyed on the way out whatever happens inside.

    Enter and leave it inside ``cancel.held()``: a cancel must not land between asking for
    the machine and knowing its id, or while it is deleted. Only the waits allow one."""
    started = time.monotonic()
    session.teardown = "no machine was created"
    with tempfile.TemporaryDirectory(prefix="lazaret-ssh-") as folder:
        keys = make_keys(Path(folder), run)
        machine_id: str | None = None
        try:
            try:
                # Some providers' images refuse a machine without an account SSH key.
                authorize = getattr(machines, "authorize", None)
                if authorize is not None:
                    authorize(name, keys.login_public)
                note("renting a machine")
                machine_id = machines.create(name, user_data(keys, max_minutes, script))
            except GpuSetupError:
                raise
            except GpuCapacityUnavailable:
                raise  # no free machine is coverage, which the step reports
            except Exception as exc:
                raise GpuSetupError(f"cannot create the machine: {_reason(exc)}") from None
            session.teardown = f"machine {machine_id}"
            note("waiting for the machine to start")
            with cancel.allowed():
                address = _wait_address(machines, machine_id, 900, sleep)
                host = RemoteHost(address, machines.ssh_user, keys, run, isolated_ssh=isolated_ssh)
                host.wait_ready(1200, sleep)
            if after_boot is not None:
                after_boot(machine_id)
            yield host
        finally:
            session.minutes = round((time.monotonic() - started) / 60, 1)
            if machine_id is not None:
                note("deleting the machine")
                try:
                    machines.destroy(machine_id)
                    session.teardown = f"machine {machine_id} destroyed"
                except Exception as exc:
                    session.teardown_ok = False
                    session.teardown = (
                        f"machine {machine_id} may still be running: {_reason(exc)}; "
                        "destroy it by hand"
                    )
                    cancel.leftover(session.teardown)


def _wait_address(
    machines: Machines, machine_id: str, timeout: float, sleep: Callable[[float], None]
) -> str:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            address = machines.address(machine_id)
        except Exception as exc:
            raise GpuSetupError(f"cannot read the machine: {_reason(exc)}") from None
        if address:
            return address
        sleep(POLL_SECONDS)
    raise GpuSetupError("the machine got no public address in time")


def _reason(exc: Exception) -> str:
    text = str(exc).strip().splitlines()[0] if str(exc).strip() else ""
    return f"{type(exc).__name__}: {text[:200]}" if text else type(exc).__name__
