"""Live, local reference checks for both filing and reversal.

The operator explicitly names the complete registry set. Never infer an empty
set from missing data or follow paths supplied by a registry. Only identities
and the reviewed configuration enter the returned stamp. A later write to an
unrelated record need not prevent reversal, but every call rescans all links.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import unicodedata
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlsplit

from agntspace.infra.source_probe import FileProbe, probe, read_verified_bytes, safe_directory


def _check(ok: object) -> None:
    if not ok:
        raise ValueError("Unverified file references")


def _unique(items: list) -> dict:
    obj = dict(items)
    _check(len(items) == len(obj))
    return obj


def _absolute(raw: str) -> Path:
    _check(isinstance(raw, str) and raw and raw.isprintable())
    path = Path(raw.replace("\\", "/"))
    _check(path.is_absolute() and not path.anchor.startswith(("\\\\", "//")))
    _check(
        all(
            ":" not in part
            and not part.endswith((".", " "))
            and not re.search(r"~[0-9]+(?:\.|$)", part)
            for part in path.parts[1:]
        )
    )
    return path


def _key(path: Path) -> str:
    return unicodedata.normalize("NFC", path.as_posix()).casefold()


def _metadata(path: Path) -> FileProbe:
    _check(not any(part.casefold().startswith("onedrive") for part in path.parts))
    info = probe(path, hash_local=False)
    _check(info.availability == "local")
    # SQLite uses its own path-based handles. Do not hand it even a hydrated
    # cloud placeholder that could become remote between checks.
    _check(not (getattr(path.lstat(), "st_file_attributes", 0) & 0x400))
    return info


def _json(path: Path, info: FileProbe, limit: int):
    _check(info.size <= limit)
    digest = probe(path).sha256
    _check(digest is not None)
    raw = read_verified_bytes(path, info, digest, limit=limit)
    return json.loads(raw, object_pairs_hook=_unique)


def _quiescent(db: Path) -> None:
    # immutable=1 suppresses SQLite side effects but also ignores the WAL.
    # Require the database to be quiescent before opening and after scanning.
    for suffix in ("-wal", "-shm", "-journal"):
        try:
            Path(str(db) + suffix).lstat()
        except FileNotFoundError:
            continue
        raise ValueError("Reference registry busy")


def _attachment(raw: str, prefix: str) -> str:
    """Canonical lexical key. Do not construct or open a filesystem path per link."""
    _check(isinstance(raw, str) and raw.isprintable())
    raw = raw.replace("\\", "/")
    if raw.startswith("attachments:"):
        tail = raw[len("attachments:") :]
    elif os.name == "nt":
        _check(len(raw) > 3 and raw[1:3] == ":/" and raw[0].isascii() and raw[0].isalpha())
        prefix, tail = raw[:3], raw[3:]
    else:
        _check(raw.startswith("/"))
        prefix, tail = "/", raw[1:]
    # Refuse non-canonical paths including parent traversal, device paths,
    # alternate data streams and unresolvable Windows short-name aliases.
    _check(":" not in tail and ("~" not in tail or not re.search(r"~[0-9]+(?:[./]|$)", tail)))
    for part in tail.split("/"):
        _check(part and not part.endswith((".", " ")))
    return unicodedata.normalize("NFC", prefix + tail).casefold()


def _digest(key: str) -> bytes:
    return hashlib.sha256(key.encode()).digest()


@dataclass
class ReferenceIndex:
    """One review request, never cached or written to disk. Writes always rescan."""

    exact: set[bytes] = field(default_factory=set)
    names: set[bytes] = field(default_factory=set)
    protected: set[str] = field(default_factory=set)

    def allows(self, source: Path, target: Path) -> bool:
        slots = {_key(_absolute(str(path))) for path in (source, target)}
        return len(slots) == 2 and all(
            _digest(slot) not in self.exact
            and _digest(slot.rsplit("/", 1)[-1]) not in self.names
            and not any(slot == p or slot.startswith(p + "/") for p in self.protected)
            for slot in slots
        )


def _commit_counter(db: Path) -> bytes:
    """SQLite's file change counter (header bytes 24-27), raised on every commit.

    It moves even when size and timestamps do not: Linux stamps file times from a
    coarse clock (a few milliseconds per tick), so a commit in the same tick as the
    previous change leaves mtime and ctime as they were. WAL commits do not raise it,
    which is why ``_quiescent`` refuses a database with a WAL file.
    """
    with db.open("rb") as handle:
        header = handle.read(100)
    _check(len(header) == 100 and header.startswith(b"SQLite format 3\x00"))
    return header[24:28]


def _zotero(db: Path, base: Path, links: ReferenceIndex) -> None:
    prefix = base.as_posix().rstrip("/") + "/"
    _quiescent(db)
    with closing(
        sqlite3.connect(db.as_uri() + "?mode=ro&immutable=1", uri=True, timeout=0)
    ) as conn:
        conn.execute("PRAGMA query_only=ON")
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 64 * 1024)
        _check(
            conn.execute(
                "SELECT type FROM pragma_table_list WHERE schema='main' AND name='itemAttachments'"
            ).fetchall()
            == [("table",)]
        )
        rows = conn.execute("SELECT linkMode, path FROM main.itemAttachments NOT INDEXED")
        for index, (mode, raw) in enumerate(rows):
            _check(index < 250_000 and type(mode) is int and mode in (0, 1, 2, 3, 4))
            if mode != 2:
                # Stored Zotero copies and linked URLs do not refer to an
                # external file. An unexpected local path is not a clearance.
                _check(
                    raw in (None, "")
                    or (mode != 3 and isinstance(raw, str) and raw.startswith("storage:"))
                )
                continue
            links.exact.add(_digest(_attachment(raw, prefix)))


def _bibliography(entries: list, links: ReferenceIndex) -> None:
    _check(isinstance(entries, list))
    for entry in entries:
        _check(
            isinstance(entry, dict) and isinstance(entry.get("cite_key"), str) and entry["cite_key"]
        )
        for column in ("source_file", "library_path", "url"):
            raw = entry.get(column, "")
            _check(isinstance(raw, str))
            if not raw:
                continue
            if raw.casefold().startswith("file:"):
                uri = urlsplit(raw)
                _check(
                    uri.netloc.casefold() in ("", "localhost")
                    and not uri.query
                    and not uri.fragment
                )
                raw = unquote(uri.path, errors="strict")
                if os.name == "nt" and re.match(r"^/[a-zA-Z]:/", raw):
                    raw = raw[1:]
                links.exact.add(_digest(_key(_absolute(raw))))
            elif raw.casefold().startswith(("https://", "http://")):
                continue
            elif Path(raw).is_absolute():
                links.exact.add(_digest(_key(_absolute(raw))))
            else:
                # KB-local source_file and library_path may be only a name.
                # An ambiguous basename is a hold, never a guess about a root.
                relative = Path(raw.replace("\\", "/"))
                _check(":" not in raw and raw.isprintable() and ".." not in relative.parts)
                _check(relative.name and not relative.name.endswith((" ", ".")))
                links.names.add(_digest(unicodedata.normalize("NFC", relative.name).casefold()))


def _base_stamp(base: Path) -> tuple[int, int]:
    _check(safe_directory(base))
    info = base.lstat()
    _check(info.st_ino)
    return info.st_dev, info.st_ino


def _guard(home: Path, links: ReferenceIndex) -> str:
    _check(safe_directory(home))
    config = home / "file-inboxes.references.json"
    files = {config: _metadata(config)}
    policy = _json(config, files[config], 65536)
    _check(
        isinstance(policy, dict)
        and set(policy) == {"version", "complete", "zotero", "bibliographies", "protected"}
    )
    _check(type(policy["version"]) is int and policy["version"] == 1 and policy["complete"] is True)
    for name in ("zotero", "bibliographies", "protected"):
        _check(isinstance(policy[name], list))
    for raw in policy["protected"]:
        path = _key(_absolute(raw)).rstrip("/")
        links.protected.add(path)

    bases = {}
    databases = []
    counters: dict[Path, bytes] = {}
    for item in policy["zotero"]:
        _check(isinstance(item, dict) and set(item) == {"database", "base"})
        db, base = _absolute(item["database"]), _absolute(item["base"])
        _check(db.name == "zotero.sqlite" and db not in files)
        links.exact.add(_digest(_key(db)))
        files[db] = _metadata(db)
        counters[db] = _commit_counter(db)
        bases[base] = _base_stamp(base)
        databases.append(db)
        _zotero(db, base, links)
    for raw in policy["bibliographies"]:
        registry = _absolute(raw)
        _check(registry.name == "bibliography.json" and registry not in files)
        links.exact.add(_digest(_key(registry)))
        files[registry] = _metadata(registry)
        _bibliography(_json(registry, files[registry], 32 << 20), links)

    # Revalidate every input after all scans. The change token can advance
    # even when size and last-write timestamps are preserved.
    for db in databases:
        _quiescent(db)
        _check(_commit_counter(db) == counters[db])
    for base, stamp in bases.items():
        _check(stamp == _base_stamp(base))
    for path, before in files.items():
        after = _metadata(path)
        _check(after == before and after.change_ns == before.change_ns)
    identity = [v.item_id for path, v in files.items() if path != config]
    canonical = json.dumps([policy, identity, list(bases.values())], sort_keys=True)
    return hashlib.sha256(canonical.encode()).hexdigest()


def reference_index(home: Path) -> tuple[str, ReferenceIndex]:
    try:
        links = ReferenceIndex()
        return _guard(home, links), links
    except (OSError, sqlite3.Error, ValueError, TypeError, RecursionError, OverflowError):
        raise ValueError("File references unavailable or linked") from None


def reference_scope(home: Path) -> str:
    """Validate and bind the complete set of explicitly configured registries."""
    return reference_index(home)[0]


def reference_guard(home: Path, source: Path, target: Path) -> str:
    """Require fresh clearance of both slots in exactly the reviewed registries."""
    scope, links = reference_index(home)
    try:
        if links.allows(source, target):
            return scope
    except (OSError, ValueError, TypeError):
        pass
    raise ValueError("File references unavailable or linked")
