"""Durable records, operation receipts, and output logs for one process server."""

import contextlib
import errno
import hashlib
import json
import os
import stat
import tempfile
from collections.abc import Collection
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from .protocol import (
    TERMINAL_PROCESS_STATUSES,
    JsonObject,
    JsonValue,
    ProcessProtocolError,
)

_STORE_VERSION = 1
_MANAGED_STATE_ROOT = Path("mistralai-vibe-harness") / "processes"
_FALLBACK_STATE_ROOT = "mistralai-vibe-harness-processes"
OUTPUT_SEGMENT_BYTES = 8 * 1024 * 1024
RETAINED_OUTPUT_SEGMENTS = 8
TERMINAL_OUTPUT_BUDGET_BYTES = 500 * 1024 * 1024
_SEGMENT_NAME_WIDTH = 20


@dataclass(frozen=True, slots=True)
class StateDirectory:
    path: Path
    degraded: bool


@dataclass(frozen=True, slots=True)
class OutputRange:
    """Absolute byte cursors of one process's retained output."""

    start: int
    end: int


@dataclass(frozen=True, slots=True)
class _OutputSegment:
    start: int
    size: int
    modified_ns: int
    path: Path

    @property
    def end(self) -> int:
        return self.start + self.size


def resolve_state_directory(
    session_id: str, state_root: str | Path | None = None
) -> StateDirectory:
    if "\0" in session_id:
        raise ProcessProtocolError(
            "invalid_session_id",
            "session_id must not contain NUL",
        )
    directory_name = f"session-{hashlib.sha256(session_id.encode('utf-8')).hexdigest()}"
    if state_root is not None:
        managed_root = Path(state_root) / _MANAGED_STATE_ROOT
        root_descriptor = _open_managed_state_root(managed_root)
        degraded = False
    else:
        xdg_state_home = os.environ.get("XDG_STATE_HOME")
        preferred_base = (
            Path(xdg_state_home) if xdg_state_home else Path.home() / ".local" / "state"
        )
        managed_root = preferred_base / _MANAGED_STATE_ROOT
        try:
            root_descriptor = _open_managed_state_root(managed_root)
            degraded = False
        except OSError:
            managed_root = Path(tempfile.gettempdir()) / _FALLBACK_STATE_ROOT
            root_descriptor = _open_managed_state_root(managed_root)
            degraded = True

    directory = managed_root / directory_name
    try:
        _create_session_directory(directory, root_descriptor)
    finally:
        if root_descriptor is not None:
            os.close(root_descriptor)
    return StateDirectory(directory, degraded=degraded)


def atomic_write_json(path: Path, value: JsonObject) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        _chmod_private(path, 0o600)
    finally:
        with contextlib.suppress(FileNotFoundError):
            temporary.unlink()


def read_json(path: Path) -> JsonObject:
    try:
        with path.open(encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, json.JSONDecodeError) as error:
        raise ProcessProtocolError(
            "corrupt_process_state",
            f"could not read process-server state from {path}",
        ) from error
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise ProcessProtocolError(
            "corrupt_process_state", "process-server state must be an object"
        )
    return cast(JsonObject, value)


class ProcessStore:
    """Persist the complete server projection for one Session."""

    def __init__(
        self,
        directory: Path,
        session_id: str,
        *,
        output_segment_bytes: int = OUTPUT_SEGMENT_BYTES,
        retained_output_segments: int = RETAINED_OUTPUT_SEGMENTS,
        terminal_output_budget_bytes: int = TERMINAL_OUTPUT_BUDGET_BYTES,
    ) -> None:
        if output_segment_bytes < 1 or retained_output_segments < 1:
            raise ValueError("output segment limits must be positive")
        if terminal_output_budget_bytes < 0:
            raise ValueError("terminal output budget must not be negative")
        self.directory = directory
        self.session_id = session_id
        self.path = directory / "store.json"
        self._output_segment_bytes = output_segment_bytes
        self._retained_output_segments = retained_output_segments
        self._terminal_output_budget_bytes = terminal_output_budget_bytes
        self._state = self._load()
        stored_cursor = self._state.get("changeCursor")
        if not isinstance(stored_cursor, int) or isinstance(stored_cursor, bool):
            raise ProcessProtocolError("corrupt_process_state", "changeCursor must be an integer")
        self._change_cursor = stored_cursor

    @property
    def change_cursor(self) -> int:
        return self._change_cursor

    def processes(self) -> list[JsonObject]:
        records = self._mapping("processes")
        result: list[JsonObject] = []
        for record in records.values():
            if not isinstance(record, dict):
                raise ProcessProtocolError(
                    "corrupt_process_state", "process record must be an object"
                )
            result.append(cast(JsonObject, deepcopy(record)))
        return result

    def get_process(self, process_id: str) -> JsonObject | None:
        value = self._mapping("processes").get(process_id)
        return cast(JsonObject, deepcopy(value)) if isinstance(value, dict) else None

    def put_process(self, record: JsonObject, *, changed: bool = True) -> None:
        process_id = record.get("processId")
        if not isinstance(process_id, str):
            raise ProcessProtocolError("corrupt_process_state", "process record has no processId")
        self._mapping("processes")[process_id] = deepcopy(record)
        if changed:
            self._advance_cursor()
        self.save()

    def begin_operation(self, operation_id: str, intent: JsonObject) -> None:
        self._mapping("intents")[operation_id] = deepcopy(intent)
        self.save()

    def abandon_operation(self, operation_id: str) -> None:
        """Forget an operation that had no effect, so the same identity can run it again."""
        self._mapping("intents").pop(operation_id, None)
        self.save()

    def get_intent(self, operation_id: str) -> JsonObject | None:
        value = self._mapping("intents").get(operation_id)
        return cast(JsonObject, deepcopy(value)) if isinstance(value, dict) else None

    def complete_operation(self, operation_id: str, receipt: JsonObject) -> None:
        self._mapping("receipts")[operation_id] = deepcopy(receipt)
        self.save()

    def complete_operation_error(
        self,
        operation_id: str,
        error: ProcessProtocolError,
    ) -> None:
        self.complete_operation(
            operation_id,
            {
                "error": {
                    "code": error.code,
                    "message": error.message,
                    "details": error.details,
                }
            },
        )

    def get_receipt(self, operation_id: str) -> JsonObject | None:
        value = self._mapping("receipts").get(operation_id)
        return cast(JsonObject, deepcopy(value)) if isinstance(value, dict) else None

    @property
    def confirmed_shutdown_nonce(self) -> str | None:
        value = self._state.get("shutdownConfirmedStartNonce")
        if value is None:
            return None
        if not isinstance(value, str) or not value:
            raise ProcessProtocolError(
                "corrupt_process_state",
                "shutdownConfirmedStartNonce must be a non-empty string or null",
            )
        return value

    def confirm_shutdown(self, start_nonce: str) -> None:
        self._state["shutdownConfirmedStartNonce"] = start_nonce
        self.save()

    def clear_shutdown_confirmation(self) -> None:
        if self.confirmed_shutdown_nonce is None:
            return
        self._state["shutdownConfirmedStartNonce"] = None
        self.save()

    def has_unresolved_start_intent(self, process_id: str) -> bool:
        receipts = self._mapping("receipts")
        return any(
            operation_id not in receipts
            and isinstance(intent, dict)
            and intent.get("kind") == "start"
            and intent.get("processId") == process_id
            for operation_id, intent in self._mapping("intents").items()
        )

    def append_output(self, process_id: str, output: bytes) -> None:
        if not output:
            return
        directory = self._output_directory(process_id)
        _make_private_directory(directory)
        segments = self._retained_output(process_id)
        created_segment = False
        remaining = memoryview(output)
        while remaining:
            current = segments[-1] if segments else None
            if (
                current is None
                or current.size >= self._output_segment_bytes
                or current.path.parent != directory
            ):
                start = current.end if current is not None else 0
                current = _OutputSegment(start, 0, 0, directory / _segment_name(start))
                segments.append(current)
                created_segment = True
            chunk = remaining[: self._output_segment_bytes - current.size]
            _append_bytes(current.path, chunk)
            segments[-1] = _OutputSegment(
                current.start, current.size + len(chunk), current.modified_ns, current.path
            )
            remaining = remaining[len(chunk) :]
        if not created_segment:
            return
        # Output is already stored; reads hide extra old segments and the next rotation retries.
        with contextlib.suppress(OSError):
            _sync_directory(directory)
            retained = segments[-self._retained_output_segments :]
            self._discard_output_except(process_id, {segment.path for segment in retained})

    def output_range(self, process_id: str) -> OutputRange:
        segments = self._retained_output(process_id)
        if not segments:
            return OutputRange(0, 0)
        return OutputRange(segments[0].start, segments[-1].end)

    def read_output(self, process_id: str, *, cursor: int, max_bytes: int) -> tuple[bytes, int]:
        """Read from ``cursor``, or from the first retained byte if it was discarded."""
        segments = self._retained_output(process_id)
        if not segments:
            return b"", 0
        position = max(cursor, segments[0].start)
        stop = min(segments[-1].end, position + max_bytes)
        chunks: list[bytes] = []
        for segment in segments:
            if position >= stop:
                break
            if segment.end <= position:
                continue
            with segment.path.open("rb") as stream:
                stream.seek(position - segment.start)
                chunk = stream.read(min(stop, segment.end) - position)
            if not chunk:
                break
            chunks.append(chunk)
            position += len(chunk)
        return b"".join(chunks), segments[-1].end

    def prune_terminal_output(self, protected_process_ids: Collection[str]) -> int:
        """Remove the oldest terminal output until the Session fits its output budget."""
        candidates: list[tuple[int, str]] = []
        stored_bytes = 0
        for value in self._mapping("processes").values():
            if not isinstance(value, dict):
                continue
            process_id = value.get("processId")
            if (
                not isinstance(process_id, str)
                or process_id in protected_process_ids
                or value.get("status") not in TERMINAL_PROCESS_STATUSES
            ):
                continue
            files = self._output_files(process_id)
            process_bytes = sum(segment.size for segment in files)
            if not process_bytes:
                continue
            stored_bytes += process_bytes
            candidates.append((max(segment.modified_ns for segment in files), process_id))

        removed = 0
        for _, process_id in sorted(candidates):
            if stored_bytes - removed <= self._terminal_output_budget_bytes:
                break
            removed += self._discard_process_output(process_id)
        return removed

    def _discard_process_output(self, process_id: str) -> int:
        # An empty segment named after the end cursor keeps the cursor range across restarts.
        end = self.output_range(process_id).end
        directory = self._output_directory(process_id)
        _make_private_directory(directory)
        marker = directory / _segment_name(end)
        _append_bytes(marker, b"")
        _sync_directory(directory)
        return self._discard_output_except(process_id, {marker})

    def _discard_output_except(self, process_id: str, retained_paths: set[Path]) -> int:
        removed = 0
        for segment in self._output_files(process_id):
            if segment.path in retained_paths:
                continue
            segment.path.unlink(missing_ok=True)
            removed += segment.size
        _sync_directory(self._output_directory(process_id))
        return removed

    def _retained_output(self, process_id: str) -> list[_OutputSegment]:
        files = self._output_files(process_id)
        if not files:
            return []
        contiguous = [files[-1]]
        for segment in reversed(files[:-1]):
            if segment.end != contiguous[0].start:
                break
            contiguous.insert(0, segment)
        return contiguous[-self._retained_output_segments :]

    def _output_files(self, process_id: str) -> list[_OutputSegment]:
        segments: list[_OutputSegment] = []
        # Older process servers kept all output of one process in a single log.
        legacy_path = self._legacy_output_path(process_id)
        with contextlib.suppress(FileNotFoundError):
            legacy_status = os.stat(legacy_path, follow_symlinks=False)
            if stat.S_ISREG(legacy_status.st_mode):
                segments.append(
                    _OutputSegment(0, legacy_status.st_size, legacy_status.st_mtime_ns, legacy_path)
                )
        directory = self._output_directory(process_id)
        try:
            directory_status = os.stat(directory, follow_symlinks=False)
        except FileNotFoundError:
            return segments
        if not stat.S_ISDIR(directory_status.st_mode):
            raise ProcessProtocolError(
                "corrupt_process_state", "process output path is not a directory"
            )
        with os.scandir(directory) as entries:
            for entry in entries:
                start = _parse_segment_name(entry.name)
                if start is None or not entry.is_file(follow_symlinks=False):
                    continue
                entry_status = entry.stat(follow_symlinks=False)
                segments.append(
                    _OutputSegment(
                        start,
                        entry_status.st_size,
                        entry_status.st_mtime_ns,
                        Path(entry.path),
                    )
                )
        segments.sort(key=lambda segment: (segment.start, segment.end))
        return segments

    def _output_directory(self, process_id: str) -> Path:
        return self.directory / f"output-{_process_digest(process_id)}"

    def _legacy_output_path(self, process_id: str) -> Path:
        return self.directory / f"output-{_process_digest(process_id)}.bin"

    def recover(self) -> None:
        changed = False
        records = self._mapping("processes")
        receipts = self._mapping("receipts")
        for process_id, value in list(records.items()):
            if not isinstance(value, dict) or value.get("status") != "running":
                continue
            recovered = cast(JsonObject, value.copy())
            recovered["status"] = "orphaned"
            recovered["exitCode"] = None
            records[process_id] = recovered
            self._advance_cursor()
            changed = True

        for operation_id, value in self._mapping("intents").items():
            if operation_id in receipts or not isinstance(value, dict):
                continue
            intent = cast(JsonObject, value)
            kind = intent.get("kind")
            process_id = intent.get("processId")
            if not isinstance(process_id, str):
                continue
            if kind == "start":
                existing_record = records.get(process_id)
                if (
                    isinstance(existing_record, dict)
                    and existing_record.get("status") in TERMINAL_PROCESS_STATUSES
                ):
                    receipts[operation_id] = {
                        "processId": process_id,
                        "status": cast(JsonValue, existing_record.get("status")),
                    }
                    changed = True
                    continue
                raw_record = intent.get("record")
                if isinstance(raw_record, dict):
                    record = cast(JsonObject, raw_record.copy())
                    record["status"] = "orphaned"
                    record["exitCode"] = None
                    records[process_id] = record
                    receipts[operation_id] = {
                        "processId": process_id,
                        "status": "orphaned",
                    }
                    self._advance_cursor()
                    changed = True
                continue
            record_value = records.get(process_id)
            if (
                isinstance(record_value, dict)
                and record_value.get("status") not in TERMINAL_PROCESS_STATUSES
            ):
                record = cast(JsonObject, record_value.copy())
                record["status"] = "orphaned"
                record["exitCode"] = None
                records[process_id] = record
                self._advance_cursor()
                changed = True

        if changed:
            self.save()
        for process_id in list(records):
            with contextlib.suppress(OSError, ProcessProtocolError):
                self._bound_legacy_output(process_id)
        with contextlib.suppress(OSError, ProcessProtocolError):
            self.prune_terminal_output(())

    def _bound_legacy_output(self, process_id: str) -> None:
        """Keep at most the per-process output limit of an older server's single log."""
        legacy_path = self._legacy_output_path(process_id)
        if not any(segment.path == legacy_path for segment in self._output_files(process_id)):
            return
        segments = self._retained_output(process_id)
        limit = self._output_segment_bytes * self._retained_output_segments
        if segments and segments[0].path == legacy_path:
            if segments[0].size <= limit:
                return
            copied = self._copy_output_tail(process_id, segments[0], limit)
            if copied is None:
                # Without room for the copy, remove the log whole and keep its end cursor.
                self._discard_process_output(process_id)
                return
            segments[0] = copied
        # Also removes a log left behind by a copy interrupted after its rename.
        self._discard_output_except(process_id, {segment.path for segment in segments})

    def _copy_output_tail(
        self, process_id: str, segment: _OutputSegment, size: int
    ) -> _OutputSegment | None:
        """Copy the newest bytes of a segment, or return None if the copy cannot be written.

        Other errors are raised and leave the segment in place.
        """
        directory = self._output_directory(process_id)
        _make_private_directory(directory)
        start = segment.end - size
        path = directory / _segment_name(start)
        temporary = directory / f".{path.name}.tmp"
        temporary.unlink(missing_ok=True)
        try:
            with segment.path.open("rb") as stream:
                stream.seek(start - segment.start)
                remaining = size
                while remaining and (
                    chunk := stream.read(min(remaining, self._output_segment_bytes))
                ):
                    try:
                        _append_bytes(temporary, chunk)
                    except OSError:
                        with contextlib.suppress(OSError):
                            temporary.unlink(missing_ok=True)
                        return None
                    remaining -= len(chunk)
            # Terminal-output cleanup removes the oldest output first, so keep the log's age.
            os.utime(temporary, ns=(segment.modified_ns, segment.modified_ns))
            os.replace(temporary, path)
        except BaseException:
            with contextlib.suppress(OSError):
                temporary.unlink(missing_ok=True)
            raise
        _sync_directory(directory)
        return _OutputSegment(start, size, segment.modified_ns, path)

    def save(self) -> None:
        self._state["changeCursor"] = self._change_cursor
        atomic_write_json(self.path, self._state)

    def _load(self) -> JsonObject:
        if not self.path.exists():
            return {
                "protocolVersion": _STORE_VERSION,
                "sessionId": self.session_id,
                "changeCursor": 0,
                "processes": {},
                "intents": {},
                "receipts": {},
                "shutdownConfirmedStartNonce": None,
            }
        state = read_json(self.path)
        stored_version = state.get("protocolVersion")
        if (
            not isinstance(stored_version, int)
            or isinstance(stored_version, bool)
            or stored_version != _STORE_VERSION
        ):
            raise ProcessProtocolError(
                "incompatible_process_server",
                "stored process-server protocol version is incompatible",
                details={
                    "serverProtocolVersion": _STORE_VERSION,
                    "storedProtocolVersion": cast(JsonValue, stored_version),
                },
            )
        if state.get("sessionId") != self.session_id:
            raise ProcessProtocolError(
                "foreign_session", "stored process state belongs to another Session"
            )
        for key in ("changeCursor", "processes", "intents", "receipts"):
            if key not in state:
                raise ProcessProtocolError(
                    "corrupt_process_state", f"process-server state has no {key}"
                )
        return state

    def _mapping(self, key: str) -> dict[str, JsonValue]:
        value = self._state.get(key)
        if not isinstance(value, dict):
            raise ProcessProtocolError("corrupt_process_state", f"{key} must be an object")
        return value

    def _advance_cursor(self) -> None:
        self._change_cursor += 1
        self._state["changeCursor"] = self._change_cursor


def _process_digest(process_id: str) -> str:
    return hashlib.sha256(process_id.encode("utf-8")).hexdigest()


def _segment_name(cursor: int) -> str:
    return f"{cursor:0{_SEGMENT_NAME_WIDTH}d}.bin"


def _parse_segment_name(name: str) -> int | None:
    value = name.removesuffix(".bin")
    if len(value) != _SEGMENT_NAME_WIDTH or not value.isascii() or not value.isdecimal():
        return None
    return int(value)


def _append_bytes(path: Path, data: memoryview | bytes) -> None:
    descriptor = os.open(
        path,
        os.O_WRONLY
        | os.O_CREAT
        | os.O_APPEND
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0),
        0o600,
    )
    try:
        remaining = memoryview(data)
        while remaining:
            written = os.write(descriptor, remaining)
            remaining = remaining[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _make_private_directory(path: Path) -> None:
    with contextlib.suppress(FileExistsError):
        os.mkdir(path, mode=0o700)
    if not stat.S_ISDIR(os.stat(path, follow_symlinks=False).st_mode):
        raise ProcessProtocolError(
            "corrupt_process_state", "process output path is not a directory"
        )


def _sync_directory(path: Path) -> None:
    if os.name == "nt":
        return
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _open_managed_state_root(path: Path) -> int | None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name == "nt":
        path.mkdir(exist_ok=True, mode=0o700)
        from .windows import protect_state_directory

        protect_state_directory(path)
        return None

    with contextlib.suppress(FileExistsError):
        os.mkdir(path, mode=0o700)
    descriptor = os.open(
        path,
        os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
    )
    try:
        _secure_posix_directory(descriptor, path)
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def _create_session_directory(path: Path, root_descriptor: int | None) -> None:
    if os.name == "nt":
        path.mkdir(exist_ok=True, mode=0o700)
        from .windows import protect_state_directory

        protect_state_directory(path)
        return

    if root_descriptor is None:
        raise AssertionError("POSIX process state root descriptor is missing")
    with contextlib.suppress(FileExistsError):
        os.mkdir(path.name, mode=0o700, dir_fd=root_descriptor)
    descriptor = os.open(
        path.name,
        os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
        dir_fd=root_descriptor,
    )
    try:
        _secure_posix_directory(descriptor, path)
    finally:
        os.close(descriptor)


def _secure_posix_directory(descriptor: int, path: Path) -> None:
    status = os.fstat(descriptor)
    if not stat.S_ISDIR(status.st_mode) or status.st_uid != os.geteuid():
        raise PermissionError(
            errno.EACCES,
            "process state directory must be owned by the effective user",
            path,
        )
    os.fchmod(descriptor, 0o700)
    if stat.S_IMODE(os.fstat(descriptor).st_mode) != 0o700:
        raise PermissionError(errno.EACCES, "process state directory is not private", path)


def _chmod_private(path: Path, mode: int) -> None:
    if os.name != "nt":
        os.chmod(path, mode)
