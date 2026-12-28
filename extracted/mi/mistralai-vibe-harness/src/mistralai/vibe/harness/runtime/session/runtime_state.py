"""The Runtime State: one Session's committed state as it is saved (ADR 0044).

One writer and one reader. ``save`` and ``save_json`` write the latest version. ``load`` reads any
version this build knows: it refuses a version it does not know before it reads a field, runs the
migration steps from the body's version up to the latest, applies the ``restore`` step its caller
gives, and validates the result last. The local journal and the Continuation State both go through
this module, so nothing else knows the layout of a saved Runtime State.

A body with no ``state_version`` key reads as the latest version, as the field's default does.
"""

import os
import sys
import threading
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from pydantic import BaseModel, JsonValue, ValidationError
from pydantic_core import from_json

from ...core import checkpoint_requires_newer_reader, saved_versions_in, saved_versions_of_bytes
from ..model import saved_state_json, validate_saved_state
from .state import RuntimeSessionState

LATEST_VERSION = 12
OLDEST_READ_VERSION = LATEST_VERSION
VERSION_KEY = "state_version"
CORE_CHECKPOINT_KEY = "core_checkpoint"

type Body = dict[str, Any]


class UnsupportedRuntimeStateVersionError(ValueError):
    """A Runtime State is in a version this build does not read."""


class SavedByNewerBuildError(UnsupportedRuntimeStateVersionError):
    """A newer build saved the Runtime State in a version this build does not read.

    Nothing is wrong with the saved Session: a build that reads that version opens it.
    """


def check_saved_versions(value: str | bytes) -> None:
    """Refuse a saved Runtime State that a newer build wrote, before any other field is read.

    Raises ``SavedByNewerBuildError`` when its ``state_version``, or the ``checkpoint_version``
    of the Core checkpoint it holds, is newer than this build reads, even when its other fields
    would not parse. Core reads ``value`` in bounded memory, wherever the versions sit; a value
    it cannot decide on (damaged, nested too deep, a number of more than 1,000 digits, a
    ``state_version`` it cannot tell from a float, or text rather than bytes) is read whole, so
    the memory bound holds for the values Core decides on. Any other value, older or damaged, is
    left to ``load``, which refuses it.
    """
    if isinstance(value, bytes) and _decided(*saved_versions_of_bytes(value, LATEST_VERSION)):
        return
    _check_saved_versions_whole(value)


def check_saved_versions_in(path: Path) -> None:
    """``check_saved_versions`` of the file at ``path``, which Core reads, never Python. Raises
    ``OSError`` when it cannot be read. A file found readable is not read again while it stays
    the same version of itself (one attach checks the same journal several times). Blocking."""
    stat = path.stat()
    newest = LATEST_VERSION
    version = _file_version(path, stat)
    changed = max(stat.st_mtime_ns, stat.st_ctime_ns)
    # On Windows the change time is the creation time, which a rewrite in place does not move.
    settled = (
        sys.platform != "win32" and stat.st_ino != 0 and time.time_ns() - changed >= _SETTLE_NS
    )
    if settled and _readable.get(version) == newest:
        return
    if not _decided(*saved_versions_in(path, newest)):
        _check_saved_versions_whole(path.read_bytes())
    # Remembered only if the file is still the version that was stat'ed before it was read.
    if settled and _file_version(path, path.stat()) == version:
        with _readable_lock:
            _readable[version] = newest
            while len(_readable) > _READABLE_SIZE:
                _readable.pop(next(iter(_readable)))


def _file_version(path: Path, stat: os.stat_result) -> tuple[str, int, int, int, int, int]:
    return (
        str(path),
        stat.st_dev,
        stat.st_ino,
        stat.st_size,
        stat.st_mtime_ns,
        stat.st_ctime_ns,
    )


_SETTLE_NS = 2_000_000_000
_READABLE_SIZE = 8
_readable: dict[tuple[str, int, int, int, int, int], int] = {}
_readable_lock = threading.Lock()


def _decided(status: str, version: int) -> bool:
    """Whether Core decided on the value, raising when it found a newer version. A tag this build
    does not know is not a decision: the value is read whole."""
    if status == "newer_state":
        raise _saved_by_newer_state(version)
    if status == "newer_checkpoint":
        raise _saved_by_newer_checkpoint(version)
    return status == "not_newer"


def _check_saved_versions_whole(value: str | bytes) -> None:
    """The check of a value read whole, for what Core does not decide on."""
    try:
        saved = _SavedVersions.model_validate_json(value)
    except ValidationError:
        return
    _refuse_saved_by_newer_build(saved.model_dump())


class _SavedVersions(BaseModel):
    """The version fields of a saved Runtime State, each read whatever its type.

    Reading only them builds no Python value for the rest of the file.
    """

    state_version: JsonValue = None
    core_checkpoint: JsonValue = None


def _refuse_saved_by_newer_build(body: Mapping[str, Any]) -> None:
    version = body.get(VERSION_KEY)
    if isinstance(version, int) and version > LATEST_VERSION:
        raise _saved_by_newer_state(version)
    checkpoint = body.get(CORE_CHECKPOINT_KEY)
    if not isinstance(checkpoint, str):
        return
    # Core reads the checkpoint's version: the Runtime keeps the checkpoint opaque.
    checkpoint_version = checkpoint_requires_newer_reader(checkpoint)
    if checkpoint_version is not None:
        raise _saved_by_newer_checkpoint(checkpoint_version)


def _saved_by_newer_state(version: int) -> SavedByNewerBuildError:
    return SavedByNewerBuildError(
        f"the Runtime State is version {version}; this build reads versions up to {LATEST_VERSION}"
    )


def _saved_by_newer_checkpoint(version: int) -> SavedByNewerBuildError:
    return SavedByNewerBuildError(
        f"the Core checkpoint is version {version}, newer than this build reads"
    )


def _unchanged(body: Body) -> Body:
    return body


def save(state: RuntimeSessionState, carry: Callable[[Body], Body] = _unchanged) -> Body:
    """The body of the latest version, with ``carry`` applied to it. The only writer of the body."""

    return carry(state.model_dump(mode="json", by_alias=True))


def save_json(state: RuntimeSessionState) -> bytes:
    """The latest version as JSON bytes, with field names: the form the local journal keeps."""

    return saved_state_json(state)


def load(
    value: str | bytes | Mapping[str, Any],
    restore: Callable[[Body], Body] = _unchanged,
    read: Callable[[type[RuntimeSessionState], object], RuntimeSessionState] = validate_saved_state,
) -> RuntimeSessionState:
    """The Runtime State a saved value holds. The only reader.

    ``value`` is JSON text or the body JSON decodes to. The versions are checked before any field
    is read, and one a newer build saved is refused as ``SavedByNewerBuildError``. The migration
    steps then bring the body to the latest version, ``restore`` puts back what the saving form
    left out, and ``read`` validates it last. The host picks ``read``: ``validate_saved_state``
    for a state it writes back, which keeps the fields another build saved, and
    ``validate_carried_state`` for a state that goes forward only (ADR 0050).
    """

    if isinstance(value, bytes):
        # Core reads the versions in bounded memory: a state a newer build saved is refused
        # before its body is decoded.
        check_saved_versions(value)
    decoded = from_json(value) if isinstance(value, str | bytes) else value
    if not isinstance(decoded, Mapping):
        # A damaged file can hold any JSON value. It is refused as a ValueError, which the
        # journal reader reports as an unreadable Session.
        raise ValueError("the Runtime State is not a JSON object")
    body = dict(decoded)
    if not isinstance(value, bytes):
        _refuse_saved_by_newer_build(body)
    version = _version(body)
    for migrate in MIGRATIONS[version - OLDEST_READ_VERSION :]:
        body = migrate(body)
    return read(RuntimeSessionState, restore(body))


def _version(body: Mapping[str, Any]) -> int:
    version = body.get(VERSION_KEY, LATEST_VERSION)
    is_int = isinstance(version, int) and not isinstance(version, bool)
    if not is_int or not OLDEST_READ_VERSION <= version <= LATEST_VERSION:
        raise UnsupportedRuntimeStateVersionError(
            f"the Runtime State is version {version!r}; this build reads versions "
            f"{OLDEST_READ_VERSION} to {LATEST_VERSION}"
        )
    return version


# Migration step i takes the body of version OLDEST_READ_VERSION + i to the next version.
MIGRATIONS: tuple[Callable[[Body], Body], ...] = ()
assert len(MIGRATIONS) == LATEST_VERSION - OLDEST_READ_VERSION
