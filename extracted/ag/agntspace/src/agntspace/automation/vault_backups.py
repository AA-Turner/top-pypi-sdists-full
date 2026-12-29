"""Local owner enrollment and scheduler for encrypted recovery snapshots."""

from __future__ import annotations

import asyncio
import base64
import logging
import os
import secrets
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from filelock import FileLock, Timeout

from agntspace.infra import backup_storage as storage
from agntspace.infra import process_mode
from agntspace.infra.credentials import CredentialStore, resolve_master_key
from agntspace.infra.vault_archive import local_path, seal

log = logging.getLogger(__name__)
DAY = 86400
POLL = 900
SERVICE = "vault_backup"


def _wrap(secret: str) -> str:
    # Reuse the user-scoped Windows protection used by the inbox journal.
    # This layer never travels with the portable recovery copy.
    from agntspace.automation.inbox_journal import _head_bytes

    return base64.b64encode(_head_bytes(secret.encode("ascii"), decrypt=False)).decode("ascii")


def _unwrap(wrapped: str) -> str:
    from agntspace.automation.inbox_journal import _head_bytes

    return _head_bytes(base64.b64decode(wrapped, validate=True), decrypt=True).decode("ascii")


class VaultBackups:
    def __init__(self, home: Path, vault: Path, mode: process_mode.ProcessMode | None = None):
        self.home = Path(home)
        self.vault = Path(vault)
        self.mode = mode
        self.policy = self.home / "vault-backup.enc"
        self.task: asyncio.Task | None = None

    def _lock(self):
        return FileLock(str(self.home / "vault-backup.run.lock"), timeout=0)

    def _validate_source(self):
        home = local_path(self.home)
        vault = local_path(self.vault)
        if (
            home.is_relative_to(vault)
            or vault.is_relative_to(home)
            or vault == Path.home()
            or vault.parent == vault
        ):
            raise ValueError("A dedicated Vault and separate app home are required")
        if not (vault / "agntspace").is_dir():
            raise ValueError("Uninitialized Vault")
        for var in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
            if os.environ.get(var) and any(
                p.is_relative_to(Path(os.environ[var]).resolve()) for p in (home, vault)
            ):
                raise ValueError("Local app home and Vault required")
        return {
            "root": str(vault),
            "device": str(vault.stat().st_dev),
            "inode": str(vault.stat().st_ino),
        }

    def _store(self):
        # A separate credential store is intentionally outside node moves.
        return CredentialStore(self.policy, master_key=resolve_master_key())

    def _load(self):
        local_path(self.policy)
        value = self._store().get(SERVICE)
        if not value:
            raise ValueError("Cannot unlock backup policy")
        return value

    def _save(self, policy):
        self._store().set(SERVICE, policy)
        if self._load() != policy:
            raise ValueError("Cannot verify policy")

    def enable(self, external: Path | None, onedrive: bool, secret: str):
        with self._lock():
            source = self._validate_source()
            if self.policy.exists() and self._load()["enabled"]:
                raise ValueError("Pause existing backups first")
            targets = {}
            if external:
                targets["external"] = storage.location("external", external, self.vault, self.home)
            if onedrive:
                consumer = os.environ.get("OneDriveConsumer")  # noqa: SIM112 - Windows account variable
                if not consumer:
                    raise ValueError("Personal OneDrive required")
                folder = Path(consumer).resolve(strict=True) / "AgntSpace Recovery"
                folder.mkdir(exist_ok=True)
                targets["onedrive"] = storage.location("onedrive", folder, self.vault, self.home)
            if not targets:
                raise ValueError("A destination is required")
            wrapped = _wrap(secret)
            if not secrets.compare_digest(_unwrap(wrapped), secret):
                raise ValueError("Recovery key protection unavailable")
            self._save(
                {
                    "source": source,
                    "enabled": True,
                    "wrapped_key": wrapped,
                    "targets": targets,
                    "results": {},
                }
            )

    def pause(self):
        with self._lock():
            policy = self._load()
            policy["enabled"] = False
            self._save(policy)

    def status(self):
        if not self.policy.exists():
            return {"enabled": False, "targets": {}}
        policy = self._load()
        status = {}
        for kind, pin in policy["targets"].items():
            item = policy["results"].get(kind, {})
            try:
                folder = storage.checked(kind, pin, self.vault, self.home)
                available = True
                present = bool(item.get("snapshot")) and (folder / item["snapshot"]).is_file()
            except (OSError, ValueError):
                available = present = False
            status[kind] = {
                **item,
                "available": available,
                "latest_present": present,
                "overdue": not 0 <= time.time() - item.get("verified_at", 0) < DAY,
                "scope": "local-sync-folder-only" if kind == "onedrive" else "separate-disk",
            }
        return {"enabled": policy["enabled"], "targets": status}

    def run(self, *, force=False):
        if not self.policy.exists():
            return False
        with self._lock():
            policy = self._load()
            if not policy["enabled"]:
                return False
            now = time.time()
            results = policy["results"]
            due = {}
            for kind, pin in policy["targets"].items():
                last = results.setdefault(kind, {})
                try:
                    folder = storage.checked(kind, pin, self.vault, self.home)
                except (OSError, ValueError):
                    last.update(attempt_at=now, result="destination-unavailable")
                    continue
                if (
                    not force
                    and last.get("result") == "verified"
                    and 0 <= now - last["verified_at"] < DAY
                    and (folder / last["snapshot"]).is_file()
                ):
                    continue
                last.update(attempt_at=now, result="interrupted")
                due[kind] = pin
            if due or any(r.get("attempt_at") == now for r in results.values()):
                self._save(policy)
            if due:
                self._snapshot(policy, due)
            return all(r.get("result") == "verified" for r in results.values())

    def _snapshot(self, policy, due):
        results = policy["results"]
        name = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ-") + secrets.token_hex(12) + ".asb"
        try:
            if self._validate_source() != policy["source"]:
                raise ValueError("Vault changed")
            with tempfile.TemporaryDirectory(dir=self.home, prefix=".sealed-") as tmp:
                source = Path(tmp) / name
                secret = _unwrap(policy["wrapped_key"])
                seal(self.vault, self.home, source, secret)
                for kind, pin in due.items():
                    try:
                        storage.publish(kind, pin, self.vault, self.home, source, secret, name)
                    except Exception:
                        results[kind]["result"] = "publication-failed"
                    else:
                        results[kind].update(
                            result="verified", verified_at=time.time(), snapshot=name
                        )
                    self._save(policy)
        except Exception:
            for kind in due:
                if results[kind]["result"] == "interrupted":
                    results[kind]["result"] = "snapshot-failed"
            self._save(policy)
            log.error("Vault snapshot failed. Check node backup status.")

    def _tick(self):
        if not self._load()["enabled"]:
            return True
        return self.run()

    async def _watch(self):
        while True:
            if self.mode is not None and process_mode.should_run_scheduler(self.mode):
                try:
                    if self.policy.exists():
                        if not await asyncio.to_thread(self._tick):
                            log.warning(
                                "Vault backup requires attention. Check node backup status."
                            )
                except Timeout:
                    log.info("Vault backup already running")
                except Exception:
                    log.error("Vault backup unavailable. Check node backup status.")
            await asyncio.sleep(POLL)

    def start(self):
        if self.task is None or self.task.done():
            self.task = asyncio.create_task(self._watch())

    def stop(self):
        if self.task is not None:
            self.task.cancel()
