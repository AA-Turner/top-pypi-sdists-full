"""CleanVerdicts: the file contents a past snapshot scanned clean under these exact rules, so a run start scans only
what changed (T9d: since #6395 every source file gets every rule; research-os took 36 s per run start, 17 s before)."""

from __future__ import annotations
import hashlib
import json
import logging
import os
import stat
import sys
import tempfile
import time
from pathlib import Path

from .....foundation.durable import homedir, removal
from .. import scanner

logger = logging.getLogger(__name__)

#: Contents kept per rule set (~70 bytes each). Past it the ones no recent snapshot used go first.
MAX_CLEAN_KEYS = 100_000
#: A cache file bigger than this is not read (~4x what MAX_CLEAN_KEYS writes).
MAX_FILE_BYTES = 32 * 1024 * 1024
#: A rule set's file is deleted once no snapshot used it this long (an older CLI's; two CLIs on one box keep theirs).
STALE_AFTER_SEC = 7 * 24 * 3600
_FORMAT = 2


def make_key(name: str, sha256: str) -> str:
    """One verdict's key: the file's basename and content hash. The name is in it because it decides how the bytes
    are read (code, notebook, text) and names a `.gz` stream's member, which the name rules check."""
    return hashlib.sha256(f"{name}\0{sha256}".encode("utf-8", "surrogateescape")).hexdigest()


def _hash_sources() -> str | None:
    """The source of the shared rules and of this capture folder (the name rules live in `code.py`), read when this
    module is imported, next to the scanner modules it describes (a later edit on disk must not relabel the rules
    already loaded). None when any of it cannot be read, or none is there (a zipped or bytecode-only install)."""
    try:
        capture = Path(scanner.__file__).parent
        rules = sorted(scanner.get_rules_folder().glob("*.py"))
        files = sorted(capture.rglob("*.py")) + rules
        if not rules or len(files) == len(rules):
            return None
        digest = hashlib.sha256()
        for path in files:
            digest.update(f"{path.parent.name}/{path.name}".encode() + b"\0" + path.read_bytes() + b"\0")
        return digest.hexdigest()
    except Exception:  # noqa: BLE001 -- no fingerprint, no cache: every file is scanned
        return None


_SOURCES = _hash_sources()


def get_rules_fingerprint() -> str | None:
    """A hash of everything a verdict depends on: the Probe version, the rules' and this folder's source, the size
    limits a scan reads by, and the Python build (its regex engine). None: nothing is cached."""
    from .....foundation.version.version import VERSION
    from .. import content_gate

    if _SOURCES is None:
        return None
    limits = (content_gate.FULL_SCAN_MAX_BYTES, content_gate.NOTEBOOK_DECODE_MAX_BYTES,
              content_gate.ARCHIVE_EXPAND_MAX_BYTES, content_gate._SCAN_CHUNK, content_gate._SCAN_OVERLAP)
    return hashlib.sha256(f"{_FORMAT}|{VERSION}|{sys.version}|{limits}|{_SOURCES}".encode()).hexdigest()[:32]


def get_verdicts_dir() -> Path:
    """``<state>/probe/scan-verdicts``: under the state folder, so a snapshot never captures it (`owndirs`)."""
    return homedir.state_base() / "probe" / "scan-verdicts"


class CleanVerdicts:
    """Contents (`make_key`) that every content check found nothing in. Only clean verdicts are kept: a file with a
    finding is scanned again every time, and the cache names no file that holds a secret. Loaded once per snapshot,
    saved once at its end, and trusted only from a folder and file this user alone owns and can write; any failure
    only costs the scans it would have saved."""

    def __init__(self, path: Path | None, keys: dict[str, None]) -> None:
        self.path = path
        self._known = keys
        self._used: dict[str, None] = {}
        self._added = 0

    @classmethod
    def load(cls) -> CleanVerdicts:
        try:
            fingerprint = get_rules_fingerprint()
            if fingerprint is not None:
                path = get_verdicts_dir() / f"{fingerprint}.json"
                if not path.parent.exists():
                    return cls(path, {})
                if _is_private_dir(path.parent):
                    return cls(path, _read_keys(path))
                logger.debug("scan verdicts: %s is not private to this user; not used", path.parent)
        except Exception:  # noqa: BLE001 -- a cache that cannot load is no cache
            logger.debug("scan verdicts: not loaded", exc_info=True)
        return cls(None, {})

    def is_clean(self, key: str) -> bool:
        if key in self._known:
            self._used[key] = None
            return True
        return False

    def add_clean(self, key: str) -> None:
        if self.path is not None and key not in self._known:
            self._known[key] = None
            self._used[key] = None
            self._added += 1

    def save(self) -> None:
        """Merge this snapshot's verdicts into the file (another process may have saved since we loaded; a save
        between our read and replace is lost, which costs only its scans): the ones used now go last, so the cap
        drops what no recent snapshot used. A snapshot that only used verdicts marks the file as used."""
        if self.path is None or not (self._added or self._used):
            return
        try:
            if removal.was_removed():
                return  # Probe was uninstalled under this process: its state stays gone
            if not self._added:
                os.utime(self.path)
                return
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            if not _is_private_dir(self.path.parent):
                return
            merged = {key: None for key in _read_keys(self.path) if key not in self._used}
            merged.update(self._used)
            keys = list(merged)[-MAX_CLEAN_KEYS:]
            fd, temporary = tempfile.mkstemp(dir=self.path.parent, prefix=".verdicts-", suffix=".tmp")
            try:
                with os.fdopen(fd, "w") as fh:
                    json.dump({"format": _FORMAT, "clean": keys}, fh, separators=(",", ":"))
                os.replace(temporary, self.path)
            except BaseException:
                os.unlink(temporary)
                raise
            self._added = 0
            _remove_stale(self.path)
        except Exception:  # noqa: BLE001 -- an unsaved cache costs the next snapshot its scans, nothing else
            logger.debug("scan verdicts: not saved", exc_info=True)


def _is_owned(info: os.stat_result) -> bool:
    """Owned by this user and writable by no one else (POSIX; elsewhere the folder's own ACLs decide)."""
    if not hasattr(os, "getuid"):
        return True
    return info.st_uid == os.getuid() and not info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)


def _is_private_dir(path: Path) -> bool:
    info = os.lstat(path)
    return stat.S_ISDIR(info.st_mode) and _is_owned(info)


def _read_keys(path: Path) -> dict[str, None]:
    """The keys in ``path``; none when it is missing, not a regular file this user owns, too big, or not ours."""
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as fh:
            info = os.fstat(fh.fileno())
            if not stat.S_ISREG(info.st_mode) or not _is_owned(info) or info.st_size > MAX_FILE_BYTES:
                return {}
            data = json.loads(fh.read())
        clean = data.get("clean") if isinstance(data, dict) and data.get("format") == _FORMAT else None
        return dict.fromkeys(key for key in clean if isinstance(key, str)) if isinstance(clean, list) else {}
    except Exception:  # noqa: BLE001 -- missing, unreadable or malformed (incl. RecursionError): no verdicts
        return {}


def _remove_stale(current: Path) -> None:
    cutoff = time.time() - STALE_AFTER_SEC
    for other in current.parent.iterdir():
        try:
            if other != current and other.suffix in (".json", ".tmp") and other.stat().st_mtime < cutoff:
                other.unlink()
        except OSError:
            pass
