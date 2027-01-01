"""Recover interrupted cloud sandboxes from private, host-side rental records."""

from __future__ import annotations

import os
import re
import secrets
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from lazaret_ml.config import SandboxConfig, Secrets
from lazaret_ml.gpu.machine import GpuSetupError, Machines
from lazaret_ml.runs import RunStateError, _FileLock, _write_atomic

DIRECTORY = ".sandbox-rentals"
NAME = r"lazaret-sandbox-[0-9a-f]{32}"


class RecoveryError(Exception):
    """The machine cannot be identified or acted on safely."""


class Cloud(Machines, Protocol):
    def find_sandbox(self, name: str) -> tuple[str, str] | None:
        """Find one matching sandbox in the configured region, or raise on ambiguity."""
        ...


class Rental(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    name: str = Field(pattern=f"^{NAME}$")
    provider: Literal["digitalocean", "aws"]
    region: str = Field(pattern=r"^[a-z0-9-]+$")
    started: int = Field(ge=0, le=32503680000)
    minutes: int = Field(gt=0, le=5256000)
    machine_id: str | None = Field(default=None, pattern=r"^[a-z0-9-]+$")

    def summary(self, state: str) -> dict[str, object]:
        start = datetime.fromtimestamp(self.started, UTC)
        expires = start + timedelta(minutes=self.minutes)
        now = datetime.now(UTC)
        return {
            **self.model_dump(),
            "started": start.isoformat(),
            "expires": expires.isoformat(),
            "elapsed_minutes": max(0, int((now - start).total_seconds() // 60)),
            "expired": now >= expires,
            "state": state,
        }


def _region(config: SandboxConfig) -> str:
    return config.aws.region if config.provider == "aws" else config.digitalocean.region


def _read(path: Path) -> Rental:
    try:
        if not path.is_file() or path.is_symlink() or path.stat().st_size > 4096:
            raise ValueError
        rental = Rental.model_validate_json(path.read_bytes())
        if rental.name != path.stem:
            raise ValueError
        return rental
    except (OSError, ValueError):
        raise RecoveryError(f"missing or invalid sandbox record: {path.name}") from None


class Tracked:
    """Persist intent before the provider call, including when its response is lost."""

    def __init__(self, machines: Machines, config: SandboxConfig, path: Path) -> None:
        self.machines = machines
        self.config = config
        self.path = path

    @property
    def ssh_user(self) -> str:
        return self.machines.ssh_user

    def create(self, name: str, user_data: str) -> str:
        config = self.config
        if config.provider == "local" or name != self.path.stem or self.path.exists():
            raise GpuSetupError("invalid sandbox rental")
        rental = Rental(
            name=name,
            provider=config.provider,
            region=_region(config),
            started=int(datetime.now(UTC).timestamp()),
            minutes=config.max_minutes,
        )
        _write_atomic(self.path, rental.model_dump_json().encode())
        # Flush the directory entry as well as the record before renting anything.
        if os.name == "posix":
            fd = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        machine_id = self.machines.create(name, user_data)
        try:
            bound = Rental.model_validate({**rental.model_dump(), "machine_id": machine_id})
            _write_atomic(self.path, bound.model_dump_json().encode())
        except (OSError, ValueError):
            # The caller hasn't received the ID yet, so its finally cannot clean up.
            self.destroy(machine_id)
            raise GpuSetupError("cannot save sandbox machine ID") from None
        return machine_id

    def address(self, machine_id: str) -> str | None:
        return self.machines.address(machine_id)

    def destroy(self, machine_id: str) -> None:
        self.machines.destroy(machine_id)
        self.path.unlink(missing_ok=True)


@contextmanager
def track(
    folder: Path, machines: Machines, config: SandboxConfig
) -> Iterator[tuple[Machines, str]]:
    """Hold an OS lock for the lifetime of the command, including normal teardown."""
    name = "lazaret-sandbox-" + secrets.token_hex(16)
    path = folder / (name + ".json")
    lock = path.with_suffix(".lock")
    if folder.is_symlink() or lock.is_symlink():
        raise GpuSetupError("unsafe sandbox recovery path")
    try:
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        with _FileLock(lock, timeout=0):
            yield Tracked(machines, config, path), name
    except (OSError, RunStateError):
        raise GpuSetupError("cannot access sandbox recovery files") from None
    finally:
        if lock.is_file() and not path.exists() and not folder.is_symlink():
            lock.unlink(missing_ok=True)


def _existing_lock(path: Path) -> Path:
    lock = path.with_suffix(".lock")
    if lock.is_symlink() or not lock.is_file():
        raise RecoveryError("missing or unsafe sandbox lock")
    return lock


def rentals(folder: Path) -> list[dict[str, object]]:
    """Local inventory, usable without provider credentials."""
    if folder.is_symlink():
        raise RecoveryError("unsafe sandbox directory")
    result = []
    for path in sorted(folder.glob("*.json")):
        if not re.fullmatch(NAME, path.stem):
            continue
        try:
            try:
                with _FileLock(_existing_lock(path), timeout=0):
                    result.append(_read(path).summary("interrupted"))
            except RunStateError:
                result.append(_read(path).summary("active"))
        except RecoveryError:
            if path.exists():
                result.append({"name": path.stem, "state": "invalid"})
    return result


def inspect_rental(
    folder: Path, name: str, config: SandboxConfig, credentials: Secrets, *, execute: bool = False
) -> dict[str, object]:
    from lazaret_ml.providers import sandbox_machines

    if not re.fullmatch(NAME, name) or folder.is_symlink():
        raise RecoveryError("invalid sandbox name or directory")
    path = folder / (name + ".json")
    rental = _read(path)
    lock = _existing_lock(path)
    try:
        with _FileLock(lock, timeout=0):
            rental = _read(path)
            if rental.provider != config.provider or rental.region != _region(config):
                raise RecoveryError("use the original sandbox provider and region")
            try:
                cloud = sandbox_machines(config, credentials)
                match = cloud.find_sandbox(name)
            except Exception:
                raise RecoveryError(
                    "cannot verify a unique sandbox; check credentials, region and tags"
                ) from None
            if match is None:
                if execute:
                    raise RecoveryError("no matching machine visible; record retained")
                return rental.summary("not-found")
            machine_id, state = match
            if rental.machine_id is not None and rental.machine_id != machine_id:
                raise RecoveryError("sandbox machine ID changed")
            result = rental.summary("interrupted")
            result.update(machine_id=machine_id, cloud_state=state)
            if execute:
                try:
                    cloud.destroy(machine_id)
                except Exception:
                    raise RecoveryError("deletion failed; check status before retrying") from None
                path.unlink()
                result["state"] = "deletion-requested"
        if execute:
            lock.unlink(missing_ok=True)
        return result
    except RunStateError:
        if execute:
            raise RecoveryError("cannot clean up an active sandbox") from None
        return rental.summary("active")
