"""Private, authenticated write-ahead snapshots for managed file inboxes.

The caller verifies the local app home and holds the policy's interprocess lock
across read, intent, filesystem operation and receipt. Only the caller decides
what a valid state transition means. This store cannot execute a receipt.

Each commit writes a fresh encrypted slot, then atomically replaces the small
independent head containing its generation and random key. A restart always
reads exactly the committed slot. Never fall back to another generation even
when the current one is damaged. The OS account and local application files
are trusted. Restoring the entire private store to an older version is outside
this boundary and requires separate operator reconciliation before reactivation.
"""

from __future__ import annotations

import ctypes
import json
import os
import secrets
import stat
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from agntspace.automation.file_inboxes import _OFFLINE, _directory

JOURNAL_DIR = "file-inboxes.journal"
_MAX_STATE = 8 << 20
_MAX_HEAD = 4096
_REPARSE = 0x400
_VERSION = b"agntspace.inbox.v1\0"


def _require(ok: bool) -> None:
    if not ok:
        raise ValueError("Check local file inbox recovery state")


def _home(home: Path) -> None:
    _directory(home, app_home=True)
    for p in (home, *home.parents):
        _require(not p.name.casefold().startswith("onedrive"))
        _require(not getattr(p.lstat(), "st_file_attributes", 0) & _REPARSE)


def _private(path: Path, *, directory: bool = False) -> os.stat_result:
    info = path.lstat()
    _require(not getattr(info, "st_file_attributes", 0) & (_REPARSE | _OFFLINE))
    if directory:
        _require(stat.S_ISDIR(info.st_mode))
    else:
        _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    if os.name != "nt":
        _require(info.st_uid == os.geteuid() and info.st_mode & 0o077 == 0)
    return info


def _read(path: Path, limit: int) -> bytes:
    info = _private(path)
    _require(0 < info.st_size <= limit)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        _require(os.path.samestat(info, os.fstat(stream.fileno())))
        data = stream.read(limit + 1)
    _require(len(data) == info.st_size and os.path.samestat(info, _private(path)))
    return data


def _sync_directory(path: Path) -> None:
    if os.name != "nt":
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def _replace(source: Path, target: Path) -> None:
    if os.name == "nt":
        move = ctypes.WinDLL("kernel32", use_last_error=True).MoveFileExW
        move.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32]
        move.restype = ctypes.c_int
        # MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH, no copy fallback.
        if not move(str(source), str(target), 0x1 | 0x8):
            raise ctypes.WinError(ctypes.get_last_error())
    else:
        os.replace(source, target)
        _sync_directory(target.parent)


def _atomic(path: Path, data: bytes) -> None:
    # Under the shared lock, one bounded staging slot suffices even after a crash.
    pending = path.parent / "pending"
    if os.path.lexists(pending):
        _private(pending)
        pending.unlink()
    if os.path.lexists(path):
        _private(path)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(pending, flags, 0o600), "wb") as stream:
        _require(stream.write(data) == len(data))
        stream.flush()
        os.fsync(stream.fileno())
    _replace(pending, path)


class _Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.c_void_p)]


def _head_bytes(data: bytes, *, decrypt: bool) -> bytes:
    """User-scope Windows DPAPI. POSIX uses a private directory and 0600 files."""
    if os.name != "nt":
        return data
    library = ctypes.WinDLL("crypt32", use_last_error=True)
    function = library.CryptUnprotectData if decrypt else library.CryptProtectData
    function.argtypes = [
        ctypes.POINTER(_Blob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.POINTER(_Blob),
    ]
    function.restype = ctypes.c_int
    free = ctypes.WinDLL("kernel32", use_last_error=True).LocalFree
    free.argtypes = [ctypes.c_void_p]
    free.restype = ctypes.c_void_p
    raw = ctypes.create_string_buffer(data)
    source = _Blob(len(data), ctypes.addressof(raw))
    result = _Blob()
    # CRYPTPROTECT_UI_FORBIDDEN. No machine-scope flag and no interactive prompt.
    if not function(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result)):
        raise ValueError("File inbox verification key unavailable")
    try:
        _require(0 < result.size <= _MAX_HEAD)
        return ctypes.string_at(result.data, result.size)
    finally:
        free(result.data)


def _validate(state: dict) -> None:
    _require(type(state) is dict and set(state) == {"active", "permits", "moves"})
    _require(state["active"] is None or type(state["active"]) is dict)
    permits = state["permits"]
    moves = state["moves"]
    _require(type(permits) is dict and len(permits) <= 1024)
    _require(type(moves) is list and len(moves) <= 4096)
    _require(all(type(key) is str and key and type(v) is dict for key, v in permits.items()))
    _require(all(type(m) is dict for m in moves))


def _projected(state: dict) -> dict:
    """Reserve room for pause, reconciliation and a verified reversal of every move.

    The transfer checks require the same file ID, revision, size, hash and mtime.
    A rename can change only the change token. Allow a full signed 64-bit decimal
    there, including on an earlier hop whose after-stamp is refreshed by undo.
    This upper bound also covers the longer intermediate undo_pending state.
    """
    active = state["active"]
    if active and active.get("pause") is None:
        active = {**active, "pause": "0" * 32}
    moves = []
    largest = 2**64 - 1
    for move in state["moves"]:
        before = move.get("before")
        if isinstance(before, dict) and move.get("state") not in ("cancelled", "reversed"):
            stamp = {**before, "change_ns": -(2**63)}
            move = {
                **move,
                "state": "undo_pending",
                "after": stamp,
                "restored": stamp,
                "filed_ns": largest,
                "requested_ns": largest,
                "reversed_ns": largest,
                "reconciled_ns": largest,
            }
            # Only reserve this extra field on receipts that support it. An
            # old full journal must still be able to pause and reverse normally.
            if "reviewed_change_ns" in move:
                move["reviewed_change_ns"] = largest
        moves.append(move)
    return {**state, "moves": moves, "active": active}


def _encode(state: dict) -> bytes:
    _validate(state)
    try:
        data = json.dumps(state, allow_nan=False, separators=(",", ":"), sort_keys=True).encode()
        _require(len(data) <= _MAX_STATE and json.loads(data) == state)
        capacity = json.dumps(_projected(state), allow_nan=False, separators=(",", ":"))
        _require(len(capacity) <= _MAX_STATE)  # ensure_ascii=True by default
        return data
    except (TypeError, RecursionError, OverflowError) as exc:
        raise ValueError("Invalid file inbox recovery state") from exc


class Journal:
    """Caller must hold the shared lock. Reads never create, repair or reset state."""

    @staticmethod
    def exists(home: Path) -> bool:
        _home(home)
        try:
            (home / JOURNAL_DIR).lstat()
        except FileNotFoundError:
            return False
        return True

    def __init__(self, home: Path, *, create: bool = False):
        self.root = home / JOURNAL_DIR
        self.head = self.root / "head"
        self._seen: bytes | None = None
        new = not self.exists(home)
        if new:
            _require(create)
            self.root.mkdir(mode=0o700)
            _sync_directory(home)
        self._identity = self._folder()
        if new:
            self._commit(1, _encode({"active": None, "permits": {}, "moves": []}))

    def _folder(self) -> bytes:
        _home(self.root.parent)
        info = _private(self.root, directory=True)
        _require(bool(info.st_ino))
        return _VERSION + f"{info.st_dev}/{info.st_ino}/{self.root}".encode()

    def _slot(self, generation: int) -> Path:
        return self.root / f"snapshot-{generation % 2}"

    def _current(self) -> tuple[bytes, dict]:
        _require(self._identity == self._folder())
        raw = _read(self.head, _MAX_HEAD)
        head = _head_bytes(raw, decrypt=True)
        _require(len(head) == 40)
        generation = int.from_bytes(head[:8], "big")
        _require(generation > 0)
        data = _read(self._slot(generation), _MAX_STATE + 28)
        _require(len(data) > 28)
        try:
            clear = AESGCM(head[8:]).decrypt(data[:12], data[12:], self._identity + head[:8])
            state = json.loads(clear)
        except (InvalidTag, RecursionError) as exc:
            raise ValueError("File inbox journal verification failed") from exc
        _validate(state)
        _require(self._identity == self._folder() and raw == _read(self.head, _MAX_HEAD))
        return head, state

    def load(self) -> dict:
        head, state = self._current()
        self._seen = head
        return state

    def write(self, state: dict) -> None:
        clear = _encode(state)
        head, _ = self._current()
        _require(self._seen is not None and secrets.compare_digest(head, self._seen))
        generation = int.from_bytes(head[:8], "big")
        _require(generation < 2**64 - 1)
        self._commit(generation + 1, clear)

    def _commit(self, generation: int, clear: bytes) -> None:
        key = AESGCM.generate_key(bit_length=256)
        sequence = generation.to_bytes(8, "big")
        head = sequence + key
        protected = _head_bytes(head, decrypt=False)
        nonce = secrets.token_bytes(12)
        payload = nonce + AESGCM(key).encrypt(nonce, clear, self._identity + sequence)
        _require(self._identity == self._folder())
        _atomic(self._slot(generation), payload)
        _require(self._identity == self._folder())
        _atomic(self.head, protected)
        # Discard the superseded slot after the durable commit point. An
        # interruption here leaves harmless ciphertext, never a fallback key.
        committed, _ = self._current()
        _require(secrets.compare_digest(committed, head))
        if generation > 1:
            previous = self._slot(generation - 1)
            _private(previous)
            previous.unlink()
            _sync_directory(self.root)
        self._seen = head
