"""What a base's library holds, by content (2026-11-24).

A file's identity is its bytes. Its name, its folder and its modified time
are where and when it was filed, and each of them changes without the file
changing: the web clipper and channel photos name every arrival afresh, the
type-date library layout files by the month of ingest, and sync tools touch
modified times. Every one of those produced a second copy of a file the
base already held (owner's wiki, 2026-11-24: 29 files held 2 to 10 times, 70
extra copies, 23 of the 29 under one name in several month folders).

``LibraryIndex`` is the one place that answers "is a file with these bytes
already in this library?". Deterministic file I/O and SQL only (Rule 12).

The index is derived from the folder and reconciled before every answer, so
it cannot claim a file that was moved or deleted; a hit is additionally
checked on disk before it is returned.
"""

from __future__ import annotations

import hashlib
import logging
import os
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from agntspace.infra.sources_db import get_sources_db

log = logging.getLogger(__name__)

_SKIP_SUFFIXES = (".reason.txt",)
_CHUNK = 1 << 20


def hash_file(path: Path) -> str:
    """SHA-256 of a file's bytes, read in chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class FiledCopy:
    kb: str
    rel_path: str
    """Path under the base's ``library/``, forward slashes."""
    name: str
    sha256: str


class LibraryIndex:
    """Content index over every base's ``library/`` folder."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = Path(db_path)
        self._lock = threading.Lock()
        self._conn = None

    def _db(self):
        if self._conn is None:
            self._conn = get_sources_db(self._db_path)
        return self._conn

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None

    # ── The derived half ────────────────────────────────────────────

    def reconcile(self, kb: str, library_dir: Path) -> dict:
        """Bring ``kb``'s rows in line with ``library_dir``.

        A file whose size and modified time match its row is kept as is; a
        new or changed file is hashed; a row whose file is gone is removed.
        Returns ``{"files", "hashed", "removed"}``.
        """
        on_disk: dict[str, tuple[Path, int, int]] = {}
        if library_dir.is_dir():
            for dirpath, dirnames, filenames in os.walk(library_dir):
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
                for name in filenames:
                    if name.startswith(".") or name.endswith(_SKIP_SUFFIXES):
                        continue
                    path = Path(dirpath) / name
                    try:
                        st = path.stat()
                    except OSError:
                        continue
                    rel = path.relative_to(library_dir).as_posix()
                    on_disk[rel] = (path, st.st_size, st.st_mtime_ns)
        hashed = removed = 0
        with self._lock:
            db = self._db()
            known = {
                r["rel_path"]: (r["size"], r["mtime_ns"])
                for r in db.execute("SELECT rel_path, size, mtime_ns FROM library_files WHERE kb = ?", (kb,))
            }
            for rel in known.keys() - on_disk.keys():
                db.execute("DELETE FROM library_files WHERE kb = ? AND rel_path = ?", (kb, rel))
                removed += 1
            for rel, (path, size, mtime_ns) in on_disk.items():
                if known.get(rel) == (size, mtime_ns):
                    continue
                try:
                    sha = hash_file(path)
                except OSError:
                    log.debug("library index: could not read %s", path, exc_info=True)
                    continue
                db.execute(
                    "INSERT INTO library_files (kb, rel_path, name, size, mtime_ns, sha256) VALUES (?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(kb, rel_path) DO UPDATE SET name = excluded.name, size = excluded.size, "
                    "mtime_ns = excluded.mtime_ns, sha256 = excluded.sha256",
                    (kb, rel, path.name, size, mtime_ns, sha),
                )
                hashed += 1
            db.commit()
        return {"files": len(on_disk), "hashed": hashed, "removed": removed}

    def copies_of(self, kb: str, library_dir: Path, sha256: str, *, size: int | None = None) -> list[FiledCopy]:
        """Every file in ``kb``'s library with these bytes, oldest path
        first. The folder is reconciled first and each hit is checked on
        disk."""
        self.reconcile(kb, library_dir)
        with self._lock:
            rows = self._db().execute(
                "SELECT rel_path, name, size FROM library_files WHERE kb = ? AND sha256 = ? ORDER BY rel_path",
                (kb, sha256),
            ).fetchall()
        return [
            FiledCopy(kb, r["rel_path"], r["name"], sha256)
            for r in rows
            if (size is None or r["size"] == size) and (library_dir / r["rel_path"]).is_file()
        ]

    def find_identical(self, kb: str, library_dir: Path, incoming: Path) -> list[FiledCopy]:
        """The library files whose bytes equal ``incoming``'s. The incoming
        file is hashed only when a library file of its size exists."""
        try:
            size = incoming.stat().st_size
        except OSError:
            return []
        self.reconcile(kb, library_dir)
        with self._lock:
            same_size = self._db().execute(
                "SELECT 1 FROM library_files WHERE kb = ? AND size = ? LIMIT 1", (kb, size),
            ).fetchone()
        if same_size is None:
            return []
        try:
            sha = hash_file(incoming)
        except OSError:
            return []
        with self._lock:
            rows = self._db().execute(
                "SELECT rel_path, name FROM library_files WHERE kb = ? AND sha256 = ? ORDER BY rel_path", (kb, sha),
            ).fetchall()
        return [
            FiledCopy(kb, r["rel_path"], r["name"], sha)
            for r in rows
            if (library_dir / r["rel_path"]).is_file()
        ]

    def duplicate_groups(self, kb: str, library_dir: Path) -> list[list[FiledCopy]]:
        """Groups of two or more library files with the same bytes."""
        self.reconcile(kb, library_dir)
        with self._lock:
            rows = self._db().execute(
                "SELECT rel_path, name, sha256 FROM library_files WHERE kb = ? AND sha256 IN ("
                "SELECT sha256 FROM library_files WHERE kb = ? GROUP BY sha256 HAVING COUNT(*) > 1) "
                "ORDER BY sha256, rel_path",
                (kb, kb),
            ).fetchall()
        groups: dict[str, list[FiledCopy]] = {}
        for r in rows:
            groups.setdefault(r["sha256"], []).append(FiledCopy(kb, r["rel_path"], r["name"], r["sha256"]))
        return [g for g in groups.values() if len(g) > 1]

    # ── The recorded half ───────────────────────────────────────────

    def record_arrival(self, kb: str, sha256: str, name: str, *, filed_as: str = "", outcome: str = "") -> None:
        """A file with bytes the base already holds arrived as ``name``."""
        with self._lock:
            db = self._db()
            db.execute(
                "INSERT INTO source_arrivals (kb, sha256, name, filed_as, outcome, seen_at) VALUES (?, ?, ?, ?, ?, ?)",
                (kb, sha256, name, filed_as, outcome, datetime.now(UTC).isoformat()),
            )
            db.commit()

    def arrival_named(self, name: str) -> bool:
        """Has a file of this name been recorded as an arrival of content a
        base already held?"""
        with self._lock:
            row = self._db().execute(
                "SELECT 1 FROM source_arrivals WHERE name = ? LIMIT 1", (name,),
            ).fetchone()
        return row is not None

    def arrivals(self, sha256: str) -> list[dict]:
        with self._lock:
            rows = self._db().execute(
                "SELECT kb, name, filed_as, outcome, seen_at FROM source_arrivals WHERE sha256 = ? ORDER BY id",
                (sha256,),
            ).fetchall()
        return [dict(r) for r in rows]
