"""Offline owner recovery. Keep the node move key inside the authenticated envelope."""

from __future__ import annotations

import base64
import os
import secrets
import sqlite3
import stat
import tempfile
from pathlib import Path
from typing import BinaryIO

import tomli_w
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from agntspace.infra import vault_move as move
from agntspace.infra.credentials import CredentialStore

MAGIC = b"AgntSpaceBackup\x01"
BLOCK = 1024 * 1024
NONCE = 12
TAG = 16
MAX_BYTES = (1 << 36) - 32  # per GCM message
MOVE_KEY = 43  # token_urlsafe(32)


def local_path(path: Path) -> Path:
    """Reject links, junctions and network aliases in local control and restore paths."""
    path = path.expanduser().absolute()
    if ".." in path.parts or path.drive.startswith("\\\\"):
        raise ValueError("Unsafe path")
    for item in (path, *path.parents):
        st = item.lstat()
        if (
            stat.S_ISLNK(st.st_mode)
            or getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError("Linked path")
    return path.resolve(strict=True)


def backup_files(root: Path, *, top: Path | None = None):
    """Fail closed on unreadable input. Never walk through a linked directory."""
    top = top or root
    with os.scandir(root) as items:
        for entry in items:
            p = Path(entry.path)
            st = entry.stat(follow_symlinks=False)
            if getattr(st, "st_file_attributes", 0) & (
                stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_OFFLINE
            ):
                raise ValueError("Offline or linked Vault entry")
            if stat.S_ISDIR(st.st_mode):
                if root == top / "agntspace" and entry.name in move.EXCLUDED_INTERNAL:
                    continue
                yield from backup_files(p, top=top)
            elif stat.S_ISREG(st.st_mode):
                yield p
            else:
                raise ValueError("Unsupported Vault entry")


def new_key() -> str:
    return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("ascii")


def _aes(secret: str):
    key = base64.b64decode(secret, altchars=b"-_", validate=True)
    if len(key) != 32:
        raise ValueError("Expected a recovery key")
    return algorithms.AES(key)


class _Sink:
    """Write gzip output directly into AES-GCM. No plaintext tar on either disk."""

    def __init__(self, stream: BinaryIO, secret: str):
        self.stream = stream
        nonce = secrets.token_bytes(NONCE)
        self.enc = Cipher(_aes(secret), modes.GCM(nonce)).encryptor()
        self.enc.authenticate_additional_data(MAGIC)
        self.stream.write(MAGIC + nonce)
        self.size = 0

    def write(self, data: bytes) -> int:
        if self.size + len(data) > MAX_BYTES:
            raise ValueError("Snapshot exceeds the single-envelope limit")
        self.stream.write(self.enc.update(data))
        self.size += len(data)
        return len(data)

    def tell(self) -> int:
        return self.size

    def finish(self):
        self.stream.write(self.enc.finalize() + self.enc.tag)
        self.stream.flush()
        os.fsync(self.stream.fileno())


def seal(root: Path, home: Path, path: Path, secret: str) -> dict:
    key = move.generate_master_key()
    if len(key) != MOVE_KEY:
        raise ValueError("Unsupported move key")
    for name in ("config.toml", "credentials.json"):
        try:
            local_path(home / name)
        except FileNotFoundError:
            if name == "config.toml":
                raise
    with path.open("xb") as stream:
        sink = _Sink(stream, secret)
        sink.write(key.encode("ascii"))
        manifest = move.build_export_archive(
            root_dir=root, app_home=home, master_key=key, out_path=path, encrypted_sink=sink
        )
        sink.finish()
    return manifest


def authenticate(path: Path, secret: str, output: BinaryIO | None = None) -> str:
    """Withhold the move key until authentication. Only write to private scratch."""
    with path.open("rb") as src:
        remaining = os.fstat(src.fileno()).st_size - len(MAGIC) - NONCE - TAG
        if not MOVE_KEY < remaining <= MAX_BYTES or src.read(len(MAGIC)) != MAGIC:
            raise ValueError("Invalid snapshot")
        ctx = Cipher(_aes(secret), modes.GCM(src.read(NONCE))).decryptor()
        ctx.authenticate_additional_data(MAGIC)
        key = ctx.update(src.read(MOVE_KEY))
        remaining -= MOVE_KEY
        while remaining:
            block = src.read(min(BLOCK, remaining))
            if not block:
                raise ValueError("Truncated snapshot")
            clear = ctx.update(block)
            if output is not None:
                output.write(clear)
            remaining -= len(block)
        ctx.finalize_with_tag(src.read(TAG))
        if src.read(1):
            raise ValueError("Unexpected trailing bytes")
    return key.decode("ascii")


def _validate(root: Path, home: Path, manifest: dict, key: str):
    if (home / move.MASTER_KEY_FILENAME).read_text().strip() != key:
        raise ValueError("Recovery key mismatch")
    store = CredentialStore(home / move.CREDENTIALS, master_key=key)
    if len(store.list_services()) != manifest["credential_services"]:
        raise ValueError("Missing credentials")
    dbs = root / "agntspace"
    if sorted(p.name for p in dbs.glob("*.db")) != sorted(manifest["databases"]):
        raise ValueError("Database list mismatch")
    for db in dbs.glob("*.db"):
        connection = sqlite3.connect(db.as_uri() + "?immutable=1", uri=True)
        try:
            if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Invalid restored database")
        finally:
            connection.close()


def recover(snapshot: Path, secret: str, destination: Path) -> dict:
    """Recover from the encrypted file and offline key alone. Never arm a live import."""
    parent = local_path(destination.parent)
    if destination.exists() or destination.is_symlink() or destination.name in ("", ".", ".."):
        raise FileExistsError("Choose a new directory")
    for var in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        if os.environ.get(var) and parent.is_relative_to(Path(os.environ[var]).resolve()):
            raise ValueError("Restore outside synced storage")
    # A private temporary directory on the selected local disk. Nothing is
    # parsed or promoted until GCM authentication completes.
    with tempfile.TemporaryDirectory(dir=parent, prefix=".agntspace-recover-") as work:
        archive = Path(work) / "move.tar.gz"
        with archive.open("xb") as out:
            key = authenticate(snapshot, secret, out)
        destination.mkdir(mode=0o700)
        home = destination / ".agntspace"
        root = destination / "Vault"
        home.mkdir(mode=0o700)
        cfg = home / "config.toml"
        cfg.write_bytes(tomli_w.dumps({"root_dir": str(root.resolve())}).encode())
        staged = move.stage_import(
            archive, root_dir=root, app_home=home, config_path=cfg, master_key=key
        )
        manifest = staged["manifest"]
        if staged["files"] != manifest["files"] + len(manifest["databases"]):
            raise ValueError("File count mismatch")
        applied = move.apply_pending_import(cfg, app_home=home)
        if not applied or not applied.get("applied"):
            raise ValueError("Restore incomplete")
        _validate(root.resolve(), home, manifest, key)
    return {
        "files": manifest["files"],
        "databases": len(manifest["databases"]),
        "credential_services": manifest["credential_services"],
    }
