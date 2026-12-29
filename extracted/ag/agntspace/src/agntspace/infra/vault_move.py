"""Moving a vault to a node (remote-node program N2 half 2, 2026-09-08).

Two machines: the one that owns the vault today (the laptop) and the one
that should own it from now on (the node). The move is a COPY with a
hand-over, never a sync (rejected on record: two SQLite writers):

  laptop  ── export ──►  archive  ── upload ──►  node stages it
                                                node restarts: the swap
  laptop parks itself (channels, routines and watchers off; the UI says
  where the vault went and offers Roll back)

**Consistency.** The eleven per-vault databases are open in the running
stack, so the archive carries SNAPSHOTS made with SQLite's online backup
API, never the live files; the rest of the vault is copied as it is.
Everything is streamed to disk — a vault is gigabytes, not a BytesIO.

**Credentials.** The app-home store is encrypted under a MACHINE-bound key,
so it cannot travel. The export re-keys every entry under a fresh master
key (`generate_master_key`), the key travels SEPARATELY from the archive
(a request header on the TLS-verified upload, a flag on the offline CLI),
and the node keeps it in its app home (`master.key`, owner-only) — the
third source `resolve_master_key` reads.

**The swap happens at the node's NEXT START.** The node that receives the
archive is running, its databases open; extracting over them would corrupt
the store. So the upload only STAGES (`<root>.incoming-<ts>`) and records
`[server] pending_import`; `apply_pending_import` runs first thing in
`agntspace start` / `start-all`, before any database opens: the current
vault is renamed aside (`<root>.before-import-<ts>`, kept), the staged one
takes its place, credentials are merged under the master key, the curated
config sections are merged, and the flag is cleared.

**Rollback** is the laptop un-parking (`clear_moved`) and the person
stopping the node; the laptop's vault was never deleted. Nothing here
deletes anything (Rule 30): the aside copies stay until the person removes
them.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import secrets
import shutil
import socket
import sqlite3
import tarfile
import tempfile
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, BinaryIO

log = logging.getLogger(__name__)

__all__ = [
    "ARCHIVE_FORMAT",
    "MASTER_KEY_FILENAME",
    "ImportRefused",
    "VaultMoveService",
    "apply_pending_import",
    "build_export_archive",
    "clear_moved",
    "curated_config",
    "generate_master_key",
    "inspect_vault",
    "mark_moved",
    "rekey_credentials",
    "snapshot_databases",
    "stage_import",
]

ARCHIVE_FORMAT = 1
MOVE_DIR = "agntspace-move"
MANIFEST = "manifest.json"
CREDENTIALS = "credentials.json"
CONFIG = "config.toml"
MASTER_KEY_FILENAME = "master.key"
PENDING_DIR = "pending-import"
# Under <root>/agntspace/ — never part of a move.
EXCLUDED_INTERNAL = ("logs", ".backups")
EXCLUDED_BASENAMES = frozenset({".DS_Store", "Thumbs.db", "desktop.ini"})
DB_SIDECAR_SUFFIXES = (".db", ".db-wal", ".db-shm", ".db-journal")
# Per-machine configuration never travels.
CONFIG_SECTIONS_NOT_MOVED = ("server", "client")
CONFIG_KEYS_NOT_MOVED = ("root_dir", "process_mode")
# Files a fresh `init` creates — a vault holding only these is FRESH.
TEMPLATE_BASENAMES = frozenset({"PROJECT.md", "README.md", "SCHEMA.md", ".gitkeep", "bibliography.json"})

Progress = Callable[[str, int, int], None]


class ImportRefused(ValueError):
    """The node's vault holds a person's data and ``replace`` was not given."""

    def __init__(self, message: str, status: dict[str, Any]) -> None:
        super().__init__(message)
        self.status = status


def generate_master_key() -> str:
    return secrets.token_urlsafe(32)


def _now_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%d-%H%M%S")


# ── what is here ─────────────────────────────────────────────────────────

INSPECT_WALK_LIMIT = 5000


def inspect_vault(root_dir: Path | str, *, limit: int = INSPECT_WALK_LIMIT) -> dict[str, Any]:
    """What a person made in this vault, counted (Rule 20): files outside
    the ``agntspace/`` internals minus the templates ``init`` writes, journal
    days, knowledge bases, bytes — and ``fresh``, true when none of it exists.

    The walk is BOUNDED: a lived-in vault is gigabytes and hundreds of
    thousands of files (measured: the owner's took over five minutes to walk,
    and this answers an HTTP request), so counting stops after ``limit``
    files. The ``fresh`` verdict stays exact — one user file decides it — and
    the counts become FLOORS, flagged ``capped`` so a reader renders "5000+"
    rather than a number that lies. Never raises."""
    root = Path(root_dir)
    out: dict[str, Any] = {"path": str(root), "exists": root.exists(), "user_files": 0, "journal_days": 0, "knowledge_bases": 0, "bytes": 0, "fresh": True, "capped": False, "walked": 0}
    if not root.exists():
        return out
    total = 0
    user_files = 0
    walked = 0
    capped = False
    try:
        for p in root.rglob("*"):
            try:
                if not p.is_file():
                    continue
                st = p.stat()
            except OSError:
                continue
            walked += 1
            total += st.st_size
            rel = p.relative_to(root)
            if rel.parts and rel.parts[0] != "agntspace" and p.name not in TEMPLATE_BASENAMES:
                user_files += 1
            if walked >= limit:
                capped = True
                break
    except OSError:
        pass
    journal = root / "agntspace-journal" / "user"
    journal_days = sum(1 for p in journal.glob("*.md")) if journal.is_dir() else 0
    knowledge = root / "agntspace-knowledge"
    kbs = sum(1 for p in knowledge.iterdir() if p.is_dir()) if knowledge.is_dir() else 0
    out.update({"user_files": user_files, "journal_days": journal_days, "knowledge_bases": kbs, "bytes": total, "capped": capped, "walked": walked})
    out["fresh"] = user_files == 0 and journal_days == 0 and kbs == 0
    return out


# ── export ───────────────────────────────────────────────────────────────

def snapshot_databases(vault_dir: Path, staging: Path, *, strict: bool = False) -> list[Path]:
    """Consistent copies of every ``*.db`` under ``vault_dir`` via SQLite's
    online backup API — the live files stay open in the running stack."""
    staging.mkdir(parents=True, exist_ok=True)
    out: list[Path] = []
    sources = (p for p in vault_dir.iterdir() if p.name.endswith(".db")) if strict else Path(vault_dir).glob("*.db")
    for src in sorted(sources):
        if strict:
            from agntspace.infra.vault_archive import local_path

            local_path(src)
        dst = staging / src.name
        try:
            # `with` on a connection commits, it does not close — close explicitly
            # or the handles outlive the snapshot (and on Windows pin the folder).
            source = sqlite3.connect(src.resolve().as_uri() + "?mode=ro", uri=True)
            try:
                target = sqlite3.connect(dst)
                try:
                    source.backup(target)
                    if strict and target.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                        raise ValueError("Database snapshot failed integrity check")
                finally:
                    target.close()
            finally:
                source.close()
            out.append(dst)
        except sqlite3.Error as exc:
            if strict:
                raise
            log.warning("snapshot of %s failed (%s); copying the file instead", src.name, exc)
            shutil.copy2(src, dst)
            out.append(dst)
    return out


def rekey_credentials(app_home: Path, master_key: str, out_path: Path, *, source_master_key: str | None = None, strict: bool = False) -> int:
    """Every entry of the app-home store, re-encrypted under ``master_key``
    into ``out_path``. Returns the number of services moved (0 = no store)."""
    from agntspace.infra.credentials import CredentialStore, resolve_master_key

    src_path = Path(app_home) / "credentials.json"
    if not src_path.is_file():
        return 0
    source = CredentialStore(src_path, master_key=source_master_key if source_master_key is not None else resolve_master_key())
    if strict and source._read_disk() is None:
        raise ValueError("Credential store cannot be read")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        out_path.unlink()
    target = CredentialStore(out_path, master_key=master_key)
    count = 0
    for service in source.list_services():
        creds = source.get(service)
        if creds:
            target.set(service, creds)
            count += 1
    if strict:
        recovered = CredentialStore(out_path, master_key=master_key)
        if count != len(source.list_services()) or count != len(recovered.list_services()):
            raise ValueError("Incomplete credential snapshot")
    return count


def curated_config(config_path: Path) -> dict[str, Any]:
    """The config sections that describe the VAULT and the person's choices
    (llm, channels, schedule, …) — never the machine's (`server`, `client`,
    `root_dir`, `process_mode`)."""
    import tomllib

    path = Path(config_path)
    if not path.is_file():
        return {}
    with open(path, "rb") as fh:
        cfg = tomllib.load(fh)
    for section in CONFIG_SECTIONS_NOT_MOVED:
        cfg.pop(section, None)
    for key in CONFIG_KEYS_NOT_MOVED:
        cfg.pop(key, None)
    sync = cfg.get("sync")
    if isinstance(sync, dict):
        sync.pop("root_dir", None)
        sync.pop("external_path", None)
    return cfg

# Files up to this size are read in worker threads and added from memory; bigger
# ones stream on the main thread (a PDF library is fine; a 2 GB video is not
# something to hold in RAM eight times over).
INLINE_READ_LIMIT = 4 * 1024 * 1024
_READ_BATCH = 256


def default_read_workers() -> int:
    """Measured 2026-09-08 on the owner's knowledge tree (20 k-file slice):
    serial 370 files/s, 8 readers 5,248/s, 16 readers 6,719/s — the reads are
    I/O + scanner bound, so more threads than cores still pay. Capped at
    twice the cores so a four-core NAS does not spawn sixteen readers."""
    return max(2, min(16, (os.cpu_count() or 4) * 2))


def _add_files(tar: tarfile.TarFile, root: Path, files: list[Path], report: Progress, total: int, *, workers: int = 8, strict: bool = False) -> int:
    """Add ``files`` to ``tar`` under ``vault/`` with the READS parallel and
    the writes in order. The per-file cost — open, stat, and on Windows the
    scanner's look at every open — dominated a million-file vault at ~60
    files/s single-threaded (measured 2026-09-08); reading in a pool takes
    that cost off the critical path while the tar stays sequential and
    deterministic. Memory is bounded by ``_READ_BATCH`` × ``INLINE_READ_LIMIT``
    at worst; ``workers <= 1`` reads inline (the reference path)."""
    import io
    from concurrent.futures import ThreadPoolExecutor

    def check_file(st: os.stat_result, fh: BinaryIO) -> None:
        opened = os.fstat(fh.fileno())
        if not os.path.samestat(opened, st) or (st.st_size, st.st_mtime_ns) != (opened.st_size, opened.st_mtime_ns):
            raise ValueError("File changed during backup")

    def read(path: Path):
        st = path.stat(follow_symlinks=not strict)
        if strict:
            import stat

            if not stat.S_ISREG(st.st_mode) or getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError("Vault entry changed type during backup")
        if st.st_size > INLINE_READ_LIMIT:
            return path, st, None
        with open(path, "rb") as fh:
            if strict:
                check_file(st, fh)
            data = fh.read()
            if strict:
                check_file(st, fh)
            return path, st, data

    def add(path: Path, st: os.stat_result, data: bytes | None) -> None:
        arc = f"vault/{path.relative_to(root).as_posix()}"
        if data is None and not strict:
            tar.add(str(path), arcname=arc, recursive=False)
            return
        info = tarfile.TarInfo(arc)
        info.size = st.st_size if data is None else len(data)
        info.mtime = int(st.st_mtime)
        info.mode = st.st_mode & 0o7777 or 0o644
        if data is None:
            with path.open("rb") as fh:
                check_file(st, fh)
                tar.addfile(info, fh)
                check_file(st, fh)
        else:
            tar.addfile(info, io.BytesIO(data))

    done = 0
    if workers <= 1:
        for path in files:
            add(*read(path))
            done += 1
            if done % 200 == 0:
                report("archive", done, total)
        return done
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="agnt-move-read") as pool:
        for start in range(0, len(files), _READ_BATCH):
            batch = files[start:start + _READ_BATCH]
            for path, st, data in pool.map(read, batch):
                add(path, st, data)
                done += 1
                if done % 200 == 0:
                    report("archive", done, total)
    return done


def build_export_archive(
    *,
    root_dir: Path,
    app_home: Path,
    master_key: str,
    out_path: Path,
    encrypted_sink: BinaryIO | None = None,
    progress: Progress | None = None,
    source_master_key: str | None = None,
    workers: int | None = None,
) -> dict[str, Any]:
    """The whole vault + consistent database snapshots + the re-keyed
    credentials + the curated config, as ``out_path`` (a gzip tar written
    to disk in a stream). Returns the manifest it embedded."""
    root = Path(root_dir)
    internals = root / "agntspace"
    report = progress or (lambda step, done, total: None)
    strict = encrypted_sink is not None
    staging = Path(tempfile.mkdtemp(prefix="agntspace-move-", dir=app_home if strict else None))
    try:
        if strict:
            from agntspace.infra.vault_archive import backup_files

            # Validate the source tree before opening any database or credential.
            if not internals.is_dir():
                raise ValueError("Missing Vault")
            checked = list(backup_files(root))
        report("snapshot", 0, 1)
        snapshots = snapshot_databases(internals, staging / "db", strict=strict) if strict or internals.is_dir() else []
        if strict and {entry.name for entry in checked if entry.parent == internals and entry.name.endswith(".db")} != {db.name for db in snapshots}:
            raise ValueError("Database list changed during backup")
        report("snapshot", 1, 1)
        services = rekey_credentials(Path(app_home), master_key, staging / CREDENTIALS, source_master_key=source_master_key, strict=strict)
        cfg = curated_config(Path(app_home) / "config.toml")
        import tomli_w

        (staging / CONFIG).write_bytes(tomli_w.dumps(cfg).encode("utf-8"))

        files: list[Path] = []
        for p in (checked if strict else root.rglob("*")):
            if not strict and not p.is_file():
                continue
            if len(files) % 1000 == 0:
                report("listing", len(files), 0)
            rel = p.relative_to(root)
            parts = rel.parts
            if parts[0] == "agntspace":
                if len(parts) > 1 and parts[1] in EXCLUDED_INTERNAL:
                    continue
                if len(parts) == 2 and p.name.endswith(DB_SIDECAR_SUFFIXES):
                    continue  # the snapshot replaces the live database
            if p.name in EXCLUDED_BASENAMES or p.name.endswith(".lock"):
                continue
            files.append(p)
        total = len(files) + len(snapshots)
        manifest = {
            "format": ARCHIVE_FORMAT,
            "created_at": datetime.now(UTC).isoformat(),
            "source_host": socket.gethostname(),
            "root_name": root.name,
            "files": len(files),
            "databases": [s.name for s in snapshots],
            "credential_services": services,
            "config_sections": sorted(cfg.keys()),
        }
        (staging / MANIFEST).write_text(json.dumps(manifest, indent=2), encoding="utf-8")

        out_path.parent.mkdir(parents=True, exist_ok=True)
        done = 0
        # Level 1: the per-file cost (open, stat, header — and on Windows the
        # scanner) dominates a vault of a million small files; bytes on a LAN
        # are not the bottleneck. Measured 2026-09-08: ~60 files/s on the
        # owner's 1.21 M-file vault, i.e. hours — the job says so (eta).
        with tarfile.open(out_path, mode="w:gz", fileobj=encrypted_sink, compresslevel=1, dereference=strict) as tar:
            done = _add_files(tar, root, files, report, total, strict=strict, workers=workers if workers is not None else default_read_workers())
            for s in snapshots:
                tar.add(str(s), arcname=f"vault/agntspace/{s.name}", recursive=False)
                done += 1
            for name in (MANIFEST, CREDENTIALS, CONFIG):
                src = staging / name
                if src.is_file():
                    tar.add(str(src), arcname=f"{MOVE_DIR}/{name}", recursive=False)
            report("archive", total, total)
        manifest["bytes"] = encrypted_sink.tell() if strict else out_path.stat().st_size
        return manifest
    finally:
        shutil.rmtree(staging, ignore_errors=True)


# ── import (stage now, apply at the next start) ─────────────────────────

def _read_manifest(archive: Path) -> dict[str, Any]:
    try:
        return _read_manifest_inner(archive)
    except (tarfile.ReadError, EOFError) as exc:
        raise ValueError(f"Not an AgntSpace move archive ({exc}).") from None


def _read_manifest_inner(archive: Path) -> dict[str, Any]:
    with tarfile.open(archive, mode="r:gz") as tar:
        for m in tar.getmembers():
            # Every member must live under one of the two known prefixes;
            # anything else (an absolute path, a stray file) refuses the whole archive.
            if not (m.name.startswith("vault/") or m.name.startswith(f"{MOVE_DIR}/")):
                raise ValueError(f"Refusing archive member {m.name!r}: not part of a move archive.")
        try:
            member = tar.getmember(f"{MOVE_DIR}/{MANIFEST}")
        except KeyError:
            raise ValueError("Not an AgntSpace move archive (no agntspace-move/manifest.json).") from None
        fh = tar.extractfile(member)
        data = json.loads(fh.read().decode("utf-8")) if fh else {}
    if not isinstance(data, dict) or int(data.get("format", 0)) != ARCHIVE_FORMAT:
        raise ValueError(f"Unsupported move archive format {data.get('format') if isinstance(data, dict) else '?'} (this AgntSpace reads {ARCHIVE_FORMAT}).")
    return data


def _safe_extract(tar: tarfile.TarFile, members: list[tarfile.TarInfo], dest: Path, strip: str) -> int:
    """Extract ``members`` under ``dest`` with every path CONFINED to it —
    no absolute names, no ``..``, no links or devices (threat-model §9.39)."""
    dest = dest.resolve()
    count = 0
    for m in members:
        if not m.name.startswith(strip):
            continue
        rel = m.name[len(strip):]
        if not rel or rel.startswith("/") or ".." in Path(rel).parts:
            raise ValueError(f"Refusing archive member {m.name!r}: it escapes the destination.")
        if not (m.isfile() or m.isdir()):
            raise ValueError(f"Refusing archive member {m.name!r}: only files and folders are accepted (no links or devices).")
        target = (dest / rel).resolve()
        if target != dest and dest not in target.parents:
            raise ValueError(f"Refusing archive member {m.name!r}: it escapes the destination.")
        if m.isdir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        src = tar.extractfile(m)
        if src is None:
            continue
        with open(target, "wb") as out:
            shutil.copyfileobj(src, out, length=1024 * 1024)
        try:
            os.utime(target, (m.mtime, m.mtime))
        except OSError:
            pass
        count += 1
    return count


def _write_private(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _load_toml(path: Path) -> dict[str, Any]:
    import tomllib

    if not Path(path).is_file():
        return {}
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def _save_toml(path: Path, data: dict[str, Any]) -> None:
    import tomli_w

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(tomli_w.dumps(data).encode("utf-8"))


def stage_import(archive_path: Path, *, root_dir: Path, app_home: Path, config_path: Path, master_key: str, replace: bool = False) -> dict[str, Any]:
    """Unpack the archive BESIDE the current vault and record it as pending.
    Refuses (``ImportRefused``) when the current vault holds a person's data
    and ``replace`` is false. Nothing in the current vault is touched."""
    archive = Path(archive_path)
    root = Path(root_dir)
    manifest = _read_manifest(archive)
    status = inspect_vault(root)
    if not status["fresh"] and not replace:
        raise ImportRefused(
            f"The vault at {root} already holds a person's data ({status['user_files']} files, {status['journal_days']} journal days, {status['knowledge_bases']} knowledge bases). Say so to replace it — the current one is kept aside, not deleted.",
            status,
        )
    stamp = _now_stamp()
    incoming = root.parent / f"{root.name}.incoming-{stamp}"
    control = Path(app_home) / PENDING_DIR
    if control.exists():
        shutil.rmtree(control, ignore_errors=True)
    control.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, mode="r:gz") as tar:
        members = tar.getmembers()
        files = _safe_extract(tar, members, incoming, "vault/")
        _safe_extract(tar, members, control, f"{MOVE_DIR}/")
    if not master_key.strip():
        raise ValueError("A master key is required — it is the key the archive's credentials were sealed under.")
    _write_private(control / MASTER_KEY_FILENAME, master_key.strip().encode("utf-8"))
    cfg = _load_toml(config_path)
    server = cfg.setdefault("server", {})
    server["pending_import"] = str(incoming)
    _save_toml(config_path, cfg)
    log.warning("vault import staged at %s (%d files); it is applied at the next start", incoming, files)
    return {"staged": str(incoming), "files": files, "manifest": manifest, "restart_required": True, "replaced": not status["fresh"], "previous": status}


def _merge_config(current: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    out = dict(current)
    for key, value in incoming.items():
        if key in CONFIG_SECTIONS_NOT_MOVED or key in CONFIG_KEYS_NOT_MOVED:
            continue
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge_config(out[key], value)
        else:
            out[key] = value
    return out


def apply_pending_import(config_path: Path, *, app_home: Path) -> dict[str, Any] | None:
    """Run FIRST THING at start, before any database opens. ``None`` when
    nothing is pending. Renames the current vault aside (kept), puts the
    staged one in its place, merges credentials under the master key and
    the curated config sections, clears the flag."""
    from agntspace.infra.credentials import CredentialStore, resolve_master_key

    cfg = _load_toml(config_path)
    server = cfg.get("server") or {}
    pending = str(server.get("pending_import") or "").strip()
    if not pending:
        return None
    incoming = Path(pending)
    control = Path(app_home) / PENDING_DIR
    if not incoming.is_dir():
        server.pop("pending_import", None)
        _save_toml(config_path, cfg)
        log.warning("pending import %s is gone; flag cleared", incoming)
        return {"applied": False, "reason": "staged vault missing", "staged": pending}
    root = Path(cfg.get("root_dir") or incoming.name.split(".incoming-")[0])
    if not Path(cfg.get("root_dir") or "").name:
        root = incoming.parent / incoming.name.split(".incoming-")[0]
    stamp = _now_stamp()
    aside: Path | None = None
    if root.exists():
        aside = root.parent / f"{root.name}.before-import-{stamp}"
        os.replace(root, aside)
    os.replace(incoming, root)

    master_key = ""
    key_file = control / MASTER_KEY_FILENAME
    if key_file.is_file():
        master_key = key_file.read_text(encoding="utf-8").strip()
    services = 0
    if master_key:
        _write_private(Path(app_home) / MASTER_KEY_FILENAME, master_key.encode("utf-8"))
        incoming_store = control / CREDENTIALS
        if incoming_store.is_file():
            current_path = Path(app_home) / "credentials.json"
            merged: dict[str, dict] = {}
            if current_path.is_file():
                try:
                    old = CredentialStore(current_path, master_key=resolve_master_key())
                    for service in old.list_services():
                        creds = old.get(service)
                        if creds:
                            merged[service] = creds
                except Exception:  # noqa: BLE001
                    log.warning("the node's own credential store could not be read; the moved entries alone are kept", exc_info=True)
            new = CredentialStore(incoming_store, master_key=master_key)
            for service in new.list_services():
                creds = new.get(service)
                if creds:
                    merged[service] = creds
            if current_path.exists():
                os.replace(current_path, current_path.with_name(f"credentials.before-import-{stamp}.json"))
            target = CredentialStore(current_path, master_key=master_key)
            for service, creds in merged.items():
                target.set(service, creds)
            services = len(merged)
    incoming_cfg = _load_toml(control / CONFIG)
    cfg = _merge_config(cfg, incoming_cfg)
    cfg["root_dir"] = str(root)
    server = cfg.setdefault("server", {})
    server.pop("pending_import", None)
    server["imported_at"] = datetime.now(UTC).isoformat()
    manifest = {}
    try:
        manifest = json.loads((control / MANIFEST).read_text(encoding="utf-8"))
        server["imported_from"] = str(manifest.get("source_host") or "")
    except Exception:  # noqa: BLE001
        pass
    _save_toml(config_path, cfg)
    shutil.rmtree(control, ignore_errors=True)
    log.warning("vault import applied: %s is the vault now (previous kept at %s); %d credential services", root, aside, services)
    return {"applied": True, "root_dir": str(root), "previous": str(aside) if aside else "", "credential_services": services, "manifest": manifest}


def apply_between_boots() -> dict[str, Any] | None:
    """What every supervisor runs between one boot and the next, with no
    child alive: apply a staged vault import (the swap needs every database
    closed) and drop the settings cache so the next boot reads the new
    root_dir. ONE function — `agntspace start`, `start-all`, the singleton
    supervisor's respawn and the multiplexer's group restart all call it.
    Never raises; ``None`` when nothing was pending."""
    from agntspace.infra.config import app_home, reset_settings

    try:
        applied = apply_pending_import(app_home() / "config.toml", app_home=app_home())
    except Exception:  # noqa: BLE001
        log.warning("a staged vault import could not be applied", exc_info=True)
        return {"applied": False, "reason": "error"}
    if applied and applied.get("applied"):
        reset_settings()
    return applied


# ── the laptop's side: parked / moved ────────────────────────────────────

def mark_moved(config_path: Path, moved_to: str) -> dict[str, Any]:
    cfg = _load_toml(config_path)
    server = cfg.setdefault("server", {})
    server["parked"] = True
    server["moved_to"] = moved_to
    server["moved_at"] = datetime.now(UTC).isoformat()
    _save_toml(config_path, cfg)
    return {"parked": True, "moved_to": moved_to, "moved_at": server["moved_at"]}


def clear_moved(config_path: Path) -> dict[str, Any]:
    cfg = _load_toml(config_path)
    server = cfg.setdefault("server", {})
    was = {"moved_to": server.get("moved_to", ""), "moved_at": server.get("moved_at", "")}
    server["parked"] = False
    server.pop("moved_to", None)
    server.pop("moved_at", None)
    _save_toml(config_path, cfg)
    return {"parked": False, **was}


class VaultMoveService:
    """The moving machine's job: pair with the node, look at what is there,
    export, upload, park. One job at a time; `status()` is what the page,
    the tool and the CLI read."""

    def __init__(self, app_state: Any, *, client_factory: Callable[[Any], Any] | None = None, pair: Callable[..., Any] | None = None) -> None:
        self._state = app_state
        self._client_factory = client_factory
        self._pair = pair
        self._job: dict[str, Any] = {"state": "idle"}
        self._task: asyncio.Task | None = None
        self._node: dict[str, Any] | None = None

    # ── reads ──
    def status(self) -> dict[str, Any]:
        out = dict(self._job)
        out["node"] = {k: v for k, v in (self._node or {}).items() if k not in ("token", "ca_pem")}
        return out

    # ── helpers ──
    def _settings(self) -> Any:
        return getattr(self._state, "settings", None)

    def _paths(self) -> tuple[Path, Path, Path]:
        s = self._settings()
        from agntspace.infra.config import app_home

        home = Path(getattr(s, "app_dir", None) or app_home())
        root = Path(getattr(s, "root_dir", None) or getattr(s, "vault_dir", None) or "")
        config_path = Path(getattr(s, "config_path", None) or home / "config.toml")
        return root, home, config_path

    def _factory(self, verify: Any):
        if self._client_factory is not None:
            return self._client_factory(verify)
        import httpx

        return httpx.AsyncClient(verify=verify, timeout=httpx.Timeout(60.0, connect=15.0, read=3600.0))

    def _node_client(self):
        assert self._node is not None
        verify: Any = True
        if self._node.get("ca_pem"):
            from agntspace.security.pairing_client import ssl_context_for_ca

            verify = ssl_context_for_ca(self._node["ca_pem"])
        return self._factory(verify)

    def _auth(self) -> dict[str, str]:
        assert self._node is not None
        return {"Authorization": f"Bearer {self._node['token']}"}

    # ── steps ──
    async def inspect(self, link_or_code: str, *, node: str | None = None, fingerprint: str | None = None, label: str = "") -> dict[str, Any]:
        """Pair with the node (the ORDER of pairing_client) and read what its
        vault holds now. Keeps the pairing for `start`."""
        if self._task is not None and not self._task.done():
            raise RuntimeError("A move is already running.")
        from agntspace.security.pairing_client import pair_with_node

        pair = self._pair or pair_with_node
        device_label = label or f"{socket.gethostname()} (moving its vault)"
        outcome = await pair(link_or_code, node=node, fingerprint=fingerprint, label=device_label, device_kind="cli", client_factory=self._factory)
        self._node = {"url": outcome.url, "label": outcome.label, "scope": outcome.scope, "token_id": outcome.token_id, "token": outcome.token, "ca_pem": outcome.ca_pem, "ca_fingerprint": outcome.ca_fingerprint, "trusted_on_first_use": outcome.trusted_on_first_use}
        async with self._node_client() as client:
            reply = await client.get(f"{outcome.url}/api/node/import/status", headers=self._auth())
        if reply.status_code != 200:
            raise RuntimeError(f"{outcome.url} answered {reply.status_code} to the import status request: {reply.text[:300]}")
        remote = reply.json()
        self._job = {"state": "inspected", "remote": remote, "inspected_at": datetime.now(UTC).isoformat()}
        return self.status()

    async def start(self, *, replace: bool = False) -> dict[str, Any]:
        if self._node is None:
            raise RuntimeError("Pair with the node first (the pairing link from its Pair a device screen).")
        if self._task is not None and not self._task.done():
            raise RuntimeError("A move is already running.")
        remote = (self._job.get("remote") or {}).get("vault") or {}
        if not remote.get("fresh", True) and not replace:
            raise ImportRefused("The node's vault already holds a person's data; confirm replacing it.", remote)
        self._job = {"state": "exporting", "step": "snapshot", "progress": {"done": 0, "total": 1, "unit": "files"}, "started_at": datetime.now(UTC).isoformat(), "replace": replace}
        self._task = asyncio.create_task(self._run(replace=replace))
        return self.status()

    def _report(self, step: str, done: int, total: int) -> None:
        """Progress with an HONEST estimate: once enough of a step is done, the
        rate measured so far projects the remainder (Rule 20 — never a guess
        typed in). A million-file vault takes hours here; the person should
        know that from the first minute, not at the end."""
        now = time.monotonic()
        if step != self._job.get("step"):
            self._step_started = now
        self._job["step"] = step
        progress: dict[str, Any] = {"done": done, "total": total, "unit": "files" if step in ("archive", "snapshot", "listing") else "bytes"}
        elapsed = now - getattr(self, "_step_started", now)
        if total and done >= 500 and elapsed > 5:
            rate = done / elapsed
            progress["rate_per_second"] = round(rate, 1)
            progress["eta_seconds"] = int((total - done) / rate) if rate > 0 else None
        self._job["progress"] = progress

    async def _run(self, *, replace: bool) -> None:
        root, home, config_path = self._paths()
        archive = home / "tmp" / f"move-{_now_stamp()}.tar.gz"
        master_key = generate_master_key()
        try:
            manifest = await asyncio.to_thread(build_export_archive, root_dir=root, app_home=home, master_key=master_key, out_path=archive, progress=self._report)
            size = archive.stat().st_size
            self._job.update({"state": "uploading", "step": "upload", "archive_bytes": size, "manifest": manifest})
            self._job["progress"] = {"done": 0, "total": size, "unit": "bytes"}
            sent = 0

            async def body():
                nonlocal sent
                with open(archive, "rb") as fh:
                    while True:
                        chunk = fh.read(1024 * 1024)
                        if not chunk:
                            break
                        sent += len(chunk)
                        self._job["progress"] = {"done": sent, "total": size, "unit": "bytes"}
                        yield chunk

            assert self._node is not None
            url = f"{self._node['url']}/api/node/import?replace={'true' if replace else 'false'}"
            headers = {**self._auth(), "Content-Type": "application/gzip", "Content-Length": str(size), "X-Agntspace-Master-Key": master_key}
            async with self._node_client() as client:
                reply = await client.post(url, content=body(), headers=headers)
            if reply.status_code != 200:
                raise RuntimeError(f"The node refused the vault ({reply.status_code}): {reply.text[:400]}")
            result = reply.json()
            moved = mark_moved(config_path, self._node["url"])
            channels = getattr(self._state, "channel_manager", None)
            if channels is not None:
                try:
                    await channels.disconnect_all()
                except Exception:  # noqa: BLE001
                    log.debug("disconnect_all after the move failed", exc_info=True)
            from agntspace.infra import process_mode as _pm

            _pm.set_parked(True)
            self._job.update({"state": "done", "step": "done", "finished_at": datetime.now(UTC).isoformat(), "result": result, "moved": moved, "master_key": master_key})
            activity = getattr(self._state, "activity_logger", None)
            if activity is not None:
                try:
                    activity.log("security", "vault_moved", f"The vault was moved to {self._node['url']}; this AgntSpace is parked", {"moved_to": self._node["url"], "files": manifest.get("files"), "bytes": size}, importance="high")
                except Exception:  # noqa: BLE001
                    pass
        except Exception as exc:  # noqa: BLE001
            log.warning("vault move failed", exc_info=True)
            self._job.update({"state": "failed", "error": str(exc), "finished_at": datetime.now(UTC).isoformat()})
        finally:
            try:
                if archive.exists():
                    archive.unlink()
            except OSError:
                pass

    async def rollback(self) -> dict[str, Any]:
        _, _, config_path = self._paths()
        was = clear_moved(config_path)
        from agntspace.infra import process_mode as _pm

        _pm.set_parked(False)
        self._job = {"state": "idle", "rolled_back_at": datetime.now(UTC).isoformat(), "was": was}
        return {"ok": True, **was, "restart_required": True, "note": "Restart this AgntSpace to resume channels, routines and watchers here — and stop AgntSpace on the node, or two machines will act on two copies."}
