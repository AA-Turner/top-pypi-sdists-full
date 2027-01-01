"""Run the sandbox on a fresh cloud machine instead of this one.

With ``sandbox.provider`` set to ``digitalocean`` or ``aws``, the first sandboxed task of
a command creates a CPU machine, and :meth:`RemoteSandbox.close` destroys it when the
command ends, whatever happened. The machine gets the same Docker + gVisor sandbox as a
local one (installed by its boot script) and the published worker image, pinned by
digest. Untrusted files then never touch this machine's kernel: only the gVisor sandbox
on a throwaway VM opens them.

The machine holds no secrets. Lazaret hands it a host key and a login key (see
:mod:`lazaret_ml.gpu.machine`), copies over its own code, and drives the machine's
sandbox through :mod:`lazaret_ml.sandbox.agent`, one SSH call per task.

The quarantine is kept on both sides. Before each task, files that are new or changed
here are uploaded; after a writable task, files that are new or changed there are
fetched back, each checked against the size and SHA-256 the agent reported. Later steps
on this machine (the hash check, the rebuild's hashes, promotion) read the same bytes.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import shlex
import tarfile
from collections.abc import Callable
from contextlib import AbstractContextManager, ExitStack
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from importlib.resources import files as package_files
from pathlib import Path
from typing import IO, Any

import lazaret_ml
from lazaret_ml import cancel
from lazaret_ml.config import SandboxConfig, Secrets
from lazaret_ml.gpu.machine import (
    GpuSetupError,
    Machines,
    RemoteHost,
    Session,
    rented,
)
from lazaret_ml.notes import note
from lazaret_ml.sandbox import recovery
from lazaret_ml.sandbox.agent import (
    CHUNK,
    MARKER,
    decode_program,
    decode_task,
    safe_name,
)
from lazaret_ml.sandbox.docker import (
    ProgramOutput,
    SandboxSetupError,
    TaskOutput,
    default_image,
)

REMOTE_BASE = "/var/lib/lazaret-remote"
VENV = "/opt/lazaret"
PACKAGE_DIR = "/opt/lazaret-pkg"
SESSIONS_FILE = "gpu_sessions.jsonl"
TRACE_CONFIG = "gvisor-trace.json"
# What the agent imports besides the standard library, pinned to this machine's versions.
AGENT_PACKAGES = ("pydantic", "python-dotenv", "pyyaml")
SETUP_SECONDS = 900
# The gVisor a remote machine installs: one release, checked by hash, never "whatever is
# current". gVisor's apt index lists only the newest release; its pool keeps them all.
# Bump on purpose; the sha256 is in gVisor's signed apt index for that release.
RUNSC_RELEASE = "20261207.4"
RUNSC_DEB_SHA256 = "a86eeaec925e1e2d642d575c355b0ae5216612c975f6583a1684cf5e77969715"
RUNSC_DEB_URL = (
    f"https://storage.googleapis.com/gvisor/releases/pool/{RUNSC_RELEASE}/binary-amd64/runsc.deb"
)
PULL_SECONDS = 1800

Renter = Callable[..., AbstractContextManager[RemoteHost]]
MachineFactory = Callable[[SandboxConfig, Secrets], Machines]


def boot_script(max_minutes: int, trace_config: str) -> str:
    """Docker, a pinned gVisor with DirectFS off and the monitored runtime, and a Python
    for the agent."""
    if "LAZARET_EOF" in trace_config:
        raise ValueError("the trace config cannot contain the heredoc marker")
    return "\n".join(
        [
            "set -euo pipefail",
            f"shutdown -h +{max_minutes} || true",
            "export DEBIAN_FRONTEND=noninteractive",
            "apt-get update -q",
            "apt-get install -y -q docker.io python3-venv ca-certificates curl",
            'test "$(dpkg --print-architecture)" = amd64',
            f"curl -fsSL -o /tmp/runsc.deb {RUNSC_DEB_URL}",
            f'echo "{RUNSC_DEB_SHA256}  /tmp/runsc.deb" | sha256sum -c -',
            "apt-get install -y -q /tmp/runsc.deb",
            "rm -f /tmp/runsc.deb",
            f"runsc --version | grep -q 'release-{RUNSC_RELEASE}$'",
            # The package ships its sidecar binaries; never fetch others by URL.
            "runsc install -download-sidecars=NEVER -- --directfs=false",
            "install -d -m 0755 /etc/lazaret",
            f"cat > /etc/lazaret/{TRACE_CONFIG} <<'LAZARET_EOF'",
            trace_config.rstrip("\n"),
            "LAZARET_EOF",
            "install -d -m 0750 /var/lib/lazaret",
            "runsc install -download-sidecars=NEVER --runtime=runsc-monitor -- --directfs=false "
            f"--pod-init-config=/etc/lazaret/{TRACE_CONFIG}",
            "systemctl restart docker",
            f"python3 -m venv {VENV}",
            f"install -d -m 0700 {REMOTE_BASE}",
        ]
    )


def agent_requirements() -> list[str]:
    try:
        return [f"{name}=={version(name)}" for name in AGENT_PACKAGES]
    except PackageNotFoundError as exc:
        raise SandboxSetupError(f"cannot pin the agent's packages: {exc}") from None


def package_files_to_copy(package: Path) -> list[tuple[str, Path]]:
    """This copy of lazaret_ml, as (name on the machine, path here)."""
    found = []
    for path in sorted(package.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            found.append(((Path("lazaret_ml") / path.relative_to(package)).as_posix(), path))
    return found


@dataclass
class _Synced:
    size: int
    mtime_ns: int
    sha256: str


class RemoteSandbox:
    """A :class:`~lazaret_ml.sandbox.docker.Sandbox` on a machine rented per command."""

    def __init__(
        self,
        config: SandboxConfig,
        secrets: Secrets,
        log_path: Path | None = None,
        machines: MachineFactory | None = None,
        renter: Renter = rented,
        package: Path | None = None,
    ) -> None:
        self.config = config
        self.secrets = secrets
        self.log_path = log_path
        self.image = config.image or default_image()
        self._machines = machines
        self._renter = renter
        self._package = package or Path(lazaret_ml.__file__).parent
        self._stack = ExitStack()
        self._host: RemoteHost | None = None
        self._failed: str | None = None
        self._description = ""
        self._synced: dict[str, dict[str, _Synced]] = {}
        self.session = Session()
        self._closed = False

    # -- the machine -------------------------------------------------------------------

    def _start(self) -> RemoteHost:
        if self._host is not None:
            return self._host
        if self._failed is not None:
            raise SandboxSetupError(self._failed)
        try:
            if "@sha256:" not in self.image:
                raise SandboxSetupError(
                    f"a remote sandbox needs the published worker image, pinned by digest; "
                    f"{self.image} is not (set sandbox.image)"
                )
            factory = self._machines
            if factory is None:
                from lazaret_ml.providers import sandbox_machines

                factory = sandbox_machines
            machines = factory(self.config, self.secrets)
            trace = (package_files("lazaret_ml") / "data" / TRACE_CONFIG).read_text("utf-8")
            with cancel.held():
                if self.log_path is not None:
                    folder = self.log_path.parent / recovery.DIRECTORY
                    machines, name = self._stack.enter_context(
                        recovery.track(folder, machines, self.config)
                    )
                else:
                    name = f"lazaret-sandbox-{secrets.token_hex(16)}"
                host = self._stack.enter_context(
                    self._renter(
                        machines,
                        name,
                        self.config.max_minutes,
                        self.session,
                        script=boot_script(self.config.max_minutes, trace),
                    )
                )
            self._install(host)
            self._host = host
            note("pulling the sandbox image")
            self._description = str(self._call({"op": "describe"}, PULL_SECONDS)["description"])
            return host
        except (GpuSetupError, SandboxSetupError) as exc:
            self._failed = f"remote sandbox: {exc}"
            self._host = None
            with cancel.held():
                self._stack.close()
            raise SandboxSetupError(self._failed) from None

    def _install(self, host: RemoteHost) -> None:
        """Copy this lazaret_ml to the machine and install what the agent imports."""
        note("setting up the sandbox machine")
        host.upload(package_files_to_copy(self._package), PACKAGE_DIR, SETUP_SECONDS, as_root=True)
        purelib = (
            f"$({VENV}/bin/python -c 'import sysconfig; print(sysconfig.get_paths()[\"purelib\"])')"
        )
        requirements = " ".join(shlex.quote(r) for r in agent_requirements())
        command = (
            f"{host.sudo}{VENV}/bin/pip install -q --disable-pip-version-check {requirements}"
            f" && echo {PACKAGE_DIR} | {host.sudo}tee {purelib}/lazaret.pth >/dev/null"
        )
        done = host.run(command, SETUP_SECONDS)
        if done.returncode != 0:
            tail = (done.stderr or done.stdout).strip()[-300:]
            raise SandboxSetupError(f"cannot install the agent on the machine: {tail}")

    def _call(self, request: dict[str, Any], timeout: float | None = None) -> dict[str, Any]:
        host = self._host
        if host is None:
            raise SandboxSetupError("the remote sandbox is not running")
        body = {
            **request,
            "config": {
                "image": self.image,
                "memory_gb": self.config.memory_gb,
                "cpus": self.config.cpus,
                "timeout_minutes": self.config.timeout_minutes,
                "dns": [str(server) for server in self.config.dns] if self.config.dns else None,
            },
        }
        encoded = base64.b64encode(json.dumps(body).encode()).decode()
        command = (
            f"echo {encoded} | base64 -d | "
            f"{host.sudo}{VENV}/bin/python -I -m lazaret_ml.sandbox.agent"
        )
        limit = timeout or self.config.timeout_minutes * 60 + 600
        done = host.run(command, limit)
        reply = None
        for line in reversed(done.stdout.splitlines()):
            if line.startswith(MARKER):
                try:
                    reply = json.loads(line[len(MARKER) :])
                except ValueError:
                    reply = None
                break
        if not isinstance(reply, dict):
            tail = (done.stderr or done.stdout).strip()[-300:]
            raise SandboxSetupError(
                f"the remote agent gave no answer (exit {done.returncode}): {tail}"
            )
        if "setup_error" in reply:
            raise SandboxSetupError(str(reply["setup_error"]))
        return reply

    def close(self) -> str | None:
        """Destroy the machine. Returns a warning when it may still be running."""
        if self._closed:
            return None
        with cancel.held():
            self._closed = True
            self._host = None
            self._stack.close()
        if self.session.teardown in (None, "no machine was created"):
            return None
        self._log()
        if not self.session.teardown_ok:
            return f"remote sandbox: {self.session.teardown}"
        return None

    def _log(self) -> None:
        """Provider, machine and minutes, kept out of run state and the manifest."""
        if self.log_path is None:
            return
        machine = {
            "digitalocean": self.config.digitalocean.size,
            "aws": self.config.aws.instance_type,
        }.get(self.config.provider, "")
        entry = {
            "kind": "sandbox",
            "provider": self.config.provider,
            "machine": machine,
            "minutes": self.session.minutes,
            "teardown_ok": self.session.teardown_ok,
            "finished": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as out:
                out.write(json.dumps(entry) + "\n")
        except OSError:
            pass  # a record for the operator, not part of the run

    # -- the Sandbox protocol -----------------------------------------------------------

    def describe(self) -> str:
        self._start()
        return f"a fresh remote machine for this command; {self._description}"

    def run_task(
        self,
        job: dict[str, Any],
        quarantine: Path,
        egress: bool,
        read_only: bool = False,
        writable: str | None = None,
    ) -> TaskOutput:
        host = self._start()
        remote = self.remote_dir(quarantine)
        try:
            removed = self._push(host, quarantine, remote)
            reply = self._call(
                {
                    "op": "task",
                    "quarantine": remote,
                    "remove": removed,
                    "job": job,
                    "egress": egress,
                    "read_only": read_only,
                    "writable": writable,
                }
            )
            output = decode_task(reply["output"])
            if not read_only or writable is not None:
                files = reply.get("files")
                if not isinstance(files, dict):
                    raise SandboxSetupError("the remote agent sent no file list")
                self._pull(host, quarantine, remote, files)
        except GpuSetupError as exc:
            raise SandboxSetupError(f"remote sandbox: {exc}") from None
        return output

    def run_program(
        self,
        command: list[str],
        quarantine: Path,
        env: dict[str, str] | None = None,
        tmpfs_mb: int = 1024,
    ) -> ProgramOutput:
        host = self._start()
        remote = self.remote_dir(quarantine)
        try:
            removed = self._push(host, quarantine, remote)
            reply = self._call(
                {
                    "op": "program",
                    "quarantine": remote,
                    "remove": removed,
                    "command": command,
                    "env": env or {},
                    "tmpfs_mb": tmpfs_mb,
                }
            )
        except GpuSetupError as exc:
            raise SandboxSetupError(f"remote sandbox: {exc}") from None
        return decode_program(reply["output"])

    # -- keeping the quarantine in step ------------------------------------------------

    @staticmethod
    def remote_dir(quarantine: Path) -> str:
        key = hashlib.sha256(str(quarantine.resolve()).encode()).hexdigest()[:16]
        return f"{REMOTE_BASE}/{key}"

    def _push(self, host: RemoteHost, quarantine: Path, remote: str) -> list[str]:
        """Upload what is new or changed here; return what the machine should delete."""
        quarantine.mkdir(parents=True, exist_ok=True)
        state = self._synced.setdefault(remote, {})
        local = _local_files(quarantine)
        changed = [
            name
            for name, info in local.items()
            if name not in state
            or (state[name].size, state[name].mtime_ns) != (info.st_size, info.st_mtime_ns)
        ]
        if changed:
            host.upload(
                [(name, quarantine / name) for name in changed],
                remote,
                SETUP_SECONDS + self.config.timeout_minutes * 60,
                as_root=True,
            )
            for name in changed:
                info = local[name]
                state[name] = _Synced(info.st_size, info.st_mtime_ns, _sha256(quarantine / name))
        removed = sorted(name for name in state if name not in local)
        for name in removed:
            del state[name]
        return removed

    def _pull(self, host: RemoteHost, quarantine: Path, remote: str, files: dict[str, Any]) -> None:
        """Fetch what is new or changed on the machine, checking every file's hash."""
        state = self._synced.setdefault(remote, {})
        expected: dict[str, tuple[int, str]] = {}
        for name, entry in files.items():
            safe_name(name)
            if not (isinstance(entry, list) and len(entry) == 2):
                raise SandboxSetupError("the remote agent sent a bad file list")
            expected[name] = (int(entry[0]), str(entry[1]))
        for name in sorted(n for n in state if n not in expected):
            target = quarantine / name
            if _inside(quarantine, target) and (target.is_file() or target.is_symlink()):
                target.unlink()
            del state[name]
        wanted = {
            name: entry
            for name, entry in expected.items()
            if name not in state or state[name].sha256 != entry[1]
        }
        if not wanted:
            return
        names = base64.b64encode("\0".join(sorted(wanted)).encode()).decode()
        command = f"echo {names} | base64 -d | {host.sudo}tar -C {remote} --null -T - -cf -"
        host.stream(
            command,
            lambda stream: extract(stream, wanted, quarantine),
            SETUP_SECONDS + self.config.timeout_minutes * 60,
        )
        for name, (_, sha) in wanted.items():
            info = (quarantine / name).stat()
            state[name] = _Synced(info.st_size, info.st_mtime_ns, sha)


# -- helpers ----------------------------------------------------------------------------


def _local_files(quarantine: Path) -> dict[str, os.stat_result]:
    found = {}
    for root, dirs, names in os.walk(quarantine):
        dirs.sort()
        for name in names:
            path = Path(root) / name
            info = path.lstat()
            if path.is_file() and not path.is_symlink():
                found[path.relative_to(quarantine).as_posix()] = info
    return found


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _inside(root: Path, target: Path) -> bool:
    """True when ``target`` is under ``root`` with no link on the way."""
    current = root
    for part in target.relative_to(root).parts[:-1]:
        current = current / part
        if current.is_symlink():
            return False
    return True


def extract(stream: IO[bytes], wanted: dict[str, tuple[int, str]], quarantine: Path) -> None:
    """Write the files in a tar stream into the quarantine, refusing anything else.

    Only regular files that were asked for are taken; each must match the size and
    SHA-256 the agent reported, or nothing more is written and SandboxSetupError is
    raised. No link, device or path outside the quarantine is ever created. A stream
    that ends early, as when the connection drops, is a SandboxSetupError too.
    """
    try:
        _extract_files(stream, wanted, quarantine)
    except (tarfile.TarError, EOFError) as exc:
        raise SandboxSetupError(
            f"the copy back from the remote sandbox was cut off ({type(exc).__name__}: {exc})"
        ) from None


def _extract_files(stream: IO[bytes], wanted: dict[str, tuple[int, str]], quarantine: Path) -> None:
    seen: set[str] = set()
    with tarfile.open(fileobj=stream, mode="r|") as archive:
        for member in archive:
            name = member.name
            if name not in wanted or name in seen or not member.isreg():
                raise SandboxSetupError(f"unexpected entry from the remote sandbox: {name[:200]!r}")
            target = quarantine / safe_name(name)
            if not _inside(quarantine, target):
                raise SandboxSetupError(f"a link is in the way of {name[:200]!r}")
            target.parent.mkdir(parents=True, exist_ok=True)
            source = archive.extractfile(member)
            if source is None:
                raise SandboxSetupError(f"cannot read {name[:200]!r} from the remote sandbox")
            partial = target.with_name(target.name + ".lazaret-partial")
            digest = hashlib.sha256()
            size = 0
            try:
                with partial.open("wb") as out:
                    while chunk := source.read(CHUNK):
                        digest.update(chunk)
                        size += len(chunk)
                        out.write(chunk)
            except BaseException:
                partial.unlink(missing_ok=True)
                raise
            if (size, digest.hexdigest()) != wanted[name]:
                partial.unlink()
                raise SandboxSetupError(
                    f"{name[:200]!r} changed on the way back from the remote sandbox"
                )
            if target.is_symlink():
                target.unlink()
            partial.replace(target)
            seen.add(name)
    missing = sorted(set(wanted) - seen)
    if missing:
        raise SandboxSetupError(
            f"the remote sandbox did not send {len(missing)} file(s), such as {missing[0]!r}"
        )
