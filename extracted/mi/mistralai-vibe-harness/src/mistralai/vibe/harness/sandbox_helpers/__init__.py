"""Versioned helpers executed inside a Session sandbox.

Run ``python -I -m mistralai.vibe.harness.sandbox_helpers`` to inspect the bundle
digest or execute one of the supported Harness built-ins.
"""

import argparse
import base64
import contextlib
import errno
import io
import json
import os
import secrets
import select
import shlex
import signal
import stat
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, BinaryIO, Literal, Required, TextIO, TypedDict, cast

from . import (
    command_guard,
    filesystem,
    images,
    line_endings,
    partial_result_frames,
    path_policy,
    process_tree,
    running_calls,
    text_encodings,
)
from ._bundle import (
    compute_bundle_digest as compute_bundle_digest,
)
from ._bundle import (
    encode_source_archive as encode_source_archive,
)
from ._bundle import (
    source_bundle as source_bundle,
)
from .results import (
    JsonValue,
    SandboxToolError,
    SandboxToolFailure,
    SandboxToolResponse,
    build_bash_tool_response,
    build_permission_denied,
    build_sandbox_tool_failure,
    build_sandbox_tool_response,
)
from .shell import (
    COMMAND_MARKER_ENV,
    WindowsCommandShell,
    windows_command_args,
)
from .shell import (
    resolve_command_shell as resolve_command_shell,
)
from .workspace import (
    get_trusted_workspace,
)

if TYPE_CHECKING:
    from .processes.windows import ProcessTreeJob

BUNDLE_DIGEST = "sha256:d8c9509b457a97ae6e0349dc695678edf162e5551bebc5aa3e53762b3e637409"
FILE_DIFF_PREVIEW_BLOCKS_ANNOTATION_KEY = "mistralai.vibe.harness.file_diff_preview_blocks"
# The exact text a write or an edit replaced, so a reader can restore the file.
# Not exact on hosts that redact secrets from tool output: the mask replaces them.
FILE_PREVIOUS_CONTENT_ANNOTATION_KEY = "mistralai.vibe.harness.file_previous_content"

MAX_FILE_BYTES = 64_000
MAX_PROCESS_OUTPUT_BYTES = 16_000
# How much of a bash command's stdout and stderr the helper keeps when the request names no
# `max_output_bytes`: the Host states its own through `SandboxTransportSettings`.
MAX_BASH_OUTPUT_BYTES = 64_000
# What each of a bash answer's streams may take in UTF-8 once JSON-encoded twice: by this helper,
# then by the host that carries its answer, such as a Temporal activity result, which Temporal
# refuses over 2 MiB. Plain text at a `max_output_bytes` of 512 KiB fits, in any script; output full
# of characters JSON escapes (up to 7 bytes each) or of invalid UTF-8 keeps less. At
# `MAX_BASH_OUTPUT_BYTES` a stream always fits.
_MAX_ENCODED_BASH_STREAM_BYTES = 768 * 1024
MAX_BASH_CAPTURED_OUTPUT_BYTES = 64 * 1024 * 1024
_OUTPUT_CHECK_INTERVAL_SECONDS = 0.01
_LEFTOVER_WRITER_GRACE_SECONDS = 0.2
_PIPE_CHUNK_BYTES = 64 * 1024
_PIPE_DRAIN_BYTES = 1024 * 1024
DEFAULT_BASH_TIMEOUT_SECONDS = 120


class SandboxHelperRequest(TypedDict, total=False):
    workspace: Required[str]
    # Trusted host-supplied directories accepted alongside `workspace` by file tools.
    extra_roots: list[str]
    # Set by a Host that runs the helper in a sandbox rather than on the
    # user's machine: a new file's line ending then comes from nearby files.
    sandbox: bool
    # The folders, besides the helper's own, that the sandbox runs from, which the file tools
    # never reach. Set by the Host from its sandbox.
    runtime_folders: list[str]
    # Trusted host-only authorization from one explicit local approval answer; never from the model.
    allow_outside_default_scope: bool
    authorized_path: str


class ReadFileRequest(SandboxHelperRequest, total=False):
    path: Required[str]
    offset: int
    limit: int | None


class WriteFileRequest(SandboxHelperRequest, total=False):
    path: Required[str]
    content: Required[str]


class BashRequest(SandboxHelperRequest, total=False):
    command: Required[str]
    timeout_seconds: int
    # How much of each of stdout and stderr to keep, in bytes, around the omission marker. The
    # Host states it; a request without one keeps `MAX_BASH_OUTPUT_BYTES`.
    max_output_bytes: int
    # Show the result so far while the command runs, as frames on the helper's stderr.
    partial_results: bool
    # The Session's command environment, which Core describes to the model: on Windows,
    # `git_bash` or `powershell` runs the command in that shell.
    command_environment: Literal["unix", "git_bash", "powershell"]
    # Names the call, so `stop_bash` can stop it while it runs. The host derives it from the call's
    # identity in its Session.
    call_key: str


class StopBashRequest(SandboxHelperRequest):
    call_key: str


class EditRequest(SandboxHelperRequest, total=False):
    file_path: Required[str]
    old_string: Required[str]
    new_string: Required[str]
    replace_all: bool


type SandboxToolRequest = (
    ReadFileRequest | WriteFileRequest | BashRequest | StopBashRequest | EditRequest
)


@dataclass(frozen=True, slots=True)
class _OperationResult:
    output: JsonValue = None
    content: list[JsonValue] | None = None
    annotations: dict[str, JsonValue] | None = None
    failure: SandboxToolFailure | None = None


def execute(operation: str, request: SandboxToolRequest) -> SandboxToolResponse:
    try:
        if operation == "read_file":
            output, content = _read_file(request)
            result = _OperationResult(output=output, content=content)
        elif operation == "write_file":
            output, preview_blocks, previous_content = _write_file(request)
            result = _OperationResult(
                output=cast(JsonValue, output),
                annotations=_file_change_annotations(preview_blocks, previous_content),
            )
        elif operation == "bash":
            return _bash(request)
        elif operation == "stop_bash":
            stopped = running_calls.stop(_required_str(request, "call_key"))
            result = _OperationResult(output={"call": stopped})
        elif operation == "edit":
            output, preview_blocks, previous_content = filesystem.edit(request)
            result = _OperationResult(
                output=cast(JsonValue, output),
                annotations=_file_change_annotations(preview_blocks, previous_content),
            )
        else:
            raise ValueError(f"unsupported sandbox helper operation: {operation}")
    except SandboxToolError as error:
        result = _OperationResult(
            failure=build_sandbox_tool_failure(
                error.code,
                error.message,
                details=error.details,
            )
        )

    return build_sandbox_tool_response(
        output=result.output,
        content=result.content,
        annotations=result.annotations,
        failure=result.failure,
    )


def _file_change_annotations(
    preview_blocks: list[filesystem.FileDiffPreviewBlock],
    previous_content: str | None,
) -> dict[str, JsonValue] | None:
    annotations: dict[str, JsonValue] = {}
    if preview_blocks:
        annotations[FILE_DIFF_PREVIEW_BLOCKS_ANNOTATION_KEY] = cast(JsonValue, preview_blocks)
    if previous_content is not None:
        annotations[FILE_PREVIOUS_CONTENT_ANNOTATION_KEY] = previous_content
    return annotations or None


COMMAND_NOT_STARTED_EXIT_CODE = 4
"""How a `bash` run exits when the sandbox ran out of a resource before the command started, so
the command did not run. Its last stderr line is `COMMAND_NOT_STARTED_MESSAGE`, then the error's
name (``ENFILE``, ``EMFILE``, ``ENOMEM`` or ``EAGAIN``), for ``EMFILE`` ``limit=`` and the open
file limit of a process, and the system's message, such as ``ENFILE: Too many open files in
system``. It holds no text of the request."""

COMMAND_NOT_STARTED_MESSAGE = "sandbox helper did not start the command"

_EXHAUSTION_ERRNOS = frozenset({errno.ENFILE, errno.EMFILE, errno.ENOMEM, errno.EAGAIN})


class CommandNotStartedError(OSError):
    """The sandbox ran out of a resource before a `bash` command started: it did not run."""


OUTPUT_FILES_NOT_CREATED_EXIT_CODE = 5
"""How a `bash` run exits when the helper could not create the files that hold the command's
output in a missing, unwritable or read-only temporary directory: the command did not run. The
host's helper commands exit the same way when they find none. Its last stderr line is
`OUTPUT_FILES_NOT_CREATED_MESSAGE`, which the helper follows with the system's message."""

OUTPUT_FILES_NOT_CREATED_MESSAGE = "sandbox has no usable temporary directory"


class OutputFilesNotCreatedError(OSError):
    """The helper could not create a `bash` command's output files: the command did not run."""


_UNUSABLE_TEMPORARY_DIRECTORY_ERRNOS = frozenset(
    {errno.ENOENT, errno.ENOTDIR, errno.EACCES, errno.EPERM, errno.EROFS}
)


PROCESS_OPERATIONS = (
    "process_start",
    "process_output",
    "process_write",
    "process_list",
    "process_stop",
    "process_wait",
    "process_dispose",
)
"""The operations `main` hands to the `processes` package."""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m mistralai.vibe.harness.sandbox_helpers")
    parser.add_argument(
        "operation",
        choices=(
            "digest",
            "read_file",
            "write_file",
            "edit",
            "bash",
            "stop_bash",
            *PROCESS_OPERATIONS,
        ),
    )
    request_source = parser.add_mutually_exclusive_group()
    request_source.add_argument("--request-base64")
    request_source.add_argument(
        "--request-file",
        help="Read the encoded request from this file, which the host removes after the run.",
    )
    arguments = parser.parse_args(argv)

    if arguments.operation == "digest":
        print(BUNDLE_DIGEST)
        return 0
    if arguments.request_file is not None:
        encoded_request = _read_request_file(arguments.request_file)
    elif arguments.request_base64 is not None:
        encoded_request = arguments.request_base64
    else:
        parser.error("--request-base64 or --request-file is required for tool operations")

    request = _decode_request(encoded_request)
    if os.name != "nt":
        # Only `bash` waits for a command it can stop and still answer for; any other
        # operation stops at once, so a cancelled write, edit, or process-server startup
        # unwinds its cleanup and does not go on.
        signal.signal(signal.SIGTERM, _request_stop if arguments.operation == "bash" else _stop_now)
    if arguments.operation in PROCESS_OPERATIONS:
        from .processes import execute as execute_process

        response = execute_process(arguments.operation, request)
    else:
        started_at = time.monotonic()
        try:
            response = execute(arguments.operation, cast(SandboxToolRequest, request))
        except CommandNotStartedError as error:
            sys.stderr.write(f"{COMMAND_NOT_STARTED_MESSAGE}: {_not_started_reason(error)}\n")
            return COMMAND_NOT_STARTED_EXIT_CODE
        except OutputFilesNotCreatedError as error:
            sys.stderr.write(f"{OUTPUT_FILES_NOT_CREATED_MESSAGE}: {error.strerror}\n")
            return OUTPUT_FILES_NOT_CREATED_EXIT_CODE
        response["duration_ms"] = round((time.monotonic() - started_at) * 1000)
    print(json.dumps(response, ensure_ascii=False, separators=(",", ":")))
    # A helper told to stop still answers, and exits as on SIGTERM: only a host that stopped it at
    # its own limit for the call reads that answer.
    return 128 + signal.SIGTERM if _stop_requested else 0


def _not_started_reason(error: OSError) -> str:
    name = errno.errorcode.get(error.errno or 0, "")
    if error.errno == errno.EMFILE and os.name != "nt":
        import resource  # noqa: PLC0415

        name += f" limit={resource.getrlimit(resource.RLIMIT_NOFILE)[0]}"
    return f"{name}: {error.strerror}"


def _read_request_file(path: str) -> str:
    """Read a request the host streamed into a file.

    Hosts stream a request too large for one command-line argument (Linux caps
    one at 128 KiB) into a file instead of passing it with `--request-base64`.
    The host owns the file and removes it after the run, so a retried run can
    read it again.
    """
    with open(path, encoding="ascii") as handle:
        return handle.read()


def _decode_request(encoded: str) -> dict[str, object]:
    try:
        raw = base64.urlsafe_b64decode(encoded.encode("ascii"))
        value = json.loads(raw)
    except (UnicodeEncodeError, ValueError) as error:
        raise ValueError("request must be URL-safe base64 JSON") from error
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise ValueError("request must be a JSON object")
    return cast(dict[str, object], value)


def _read_file_window(
    target: Path,
    encoding: text_encodings.TextEncoding,
    *,
    offset: int,
    limit: int | None,
) -> tuple[list[str], int, int, bool, int]:
    """One candidate's window: parts, UTF-8 bytes, lines read, truncated, and
    the bytes that are not valid UTF-8 it shows as U+FFFD.

    Raises `UnicodeDecodeError` when the file is not text in ``encoding``, so
    the caller tries the next candidate with no state carried over.
    """
    parts: list[str] = []
    returned_bytes = 0
    lines_read = 0
    was_truncated = False
    escaped = 0
    with target.open("r", encoding=encoding.codec, errors=encoding.errors, newline="") as handle:
        for line_index, line in enumerate(handle):
            if line_index < offset:
                continue
            if limit is not None and lines_read >= limit:
                was_truncated = True
                break
            shown_line, line_escaped = text_encodings.shown_with_count(line)
            encoded = shown_line.encode("utf-8")
            remaining = MAX_FILE_BYTES - returned_bytes
            if len(encoded) <= remaining:
                parts.append(shown_line)
                returned_bytes += len(encoded)
                lines_read += 1
                escaped += line_escaped
                continue
            cut = encoded[:remaining].decode("utf-8", errors="ignore")
            if cut:
                parts.append(cut)
                returned_bytes += len(cut.encode("utf-8"))
                lines_read += 1
                if line_escaped:
                    escaped += text_encodings.count_escaped(line[: len(cut)])
            was_truncated = True
            break
    return parts, returned_bytes, lines_read, was_truncated, escaped


def _read_file(request: Mapping[str, object]) -> tuple[JsonValue, list[JsonValue] | None]:
    workspace = get_trusted_workspace(request)
    requested_path = _required_str(request, "path")
    resolved = path_policy.resolve_file_tool_path(
        workspace,
        requested_path,
        runtime_folders=path_policy.trusted_runtime_folders(request),
        extra_roots=path_policy.get_trusted_extra_roots(request),
        allow_outside_default_scope=request.get("allow_outside_default_scope") is True,
        authorized_path=path_policy.optional_authorized_path(request),
    )
    target = resolved.path
    offset = _nonnegative_int(request, "offset", default=0)
    limit = _positive_optional_int(request, "limit")
    if not target.exists():
        raise SandboxToolError(
            "missing_file",
            f"File not found: {requested_path}",
            details={"path": requested_path},
        )
    if not target.is_file():
        raise SandboxToolError(
            "invalid_path",
            f"Path is not a file: {requested_path}",
            details={"path": requested_path},
        )

    try:
        with target.open("rb") as handle:
            prefix = handle.read(filesystem.SNIFF_BYTES)
            mime_type = images.image_mime_type(prefix)
            if mime_type is not None:
                # Bounded read: the file can grow after `fstat`.
                data = prefix + handle.read(images.MAX_IMAGE_BYTES + 1 - len(prefix))
                if len(data) > images.MAX_IMAGE_BYTES:
                    size = max(os.fstat(handle.fileno()).st_size, len(data))
                    raise images.image_too_large(requested_path, size)
                return images.image_read(str(target), data, mime_type)
            sample = prefix + handle.read(line_endings.MAX_NEWLINE_SNIFF_BYTES - len(prefix))
            lookahead = (
                handle.read(3) if len(sample) == line_endings.MAX_NEWLINE_SNIFF_BYTES else b""
            )
    except PermissionError as error:
        raise build_permission_denied(target) from error
    if images.is_binary(prefix):
        raise images.binary_file(requested_path)

    file_size_bytes = target.stat().st_size
    for encoding in text_encodings.candidate_encodings(sample, lookahead=lookahead):
        if b"\x00" in prefix and not encoding.codec.startswith(("utf-16", "utf-32")):
            raise images.binary_file(requested_path)
        try:
            attempt = _read_file_window(target, encoding, offset=offset, limit=limit)
        except PermissionError as error:
            raise build_permission_denied(target) from error
        except UnicodeDecodeError:
            continue
        parts, returned_bytes, lines_read, was_truncated, escaped = attempt
        # Only the single-byte fallbacks get the control-character guard: a
        # UTF-8 or UTF-16 read keeps control characters, so a log with
        # terminal colours still reads, while a binary that decodes as
        # cp1252/latin-1 garble with C1 controls is refused.
        if not encoding.is_unicode and filesystem.has_control_characters("".join(parts)):
            raise images.binary_file(requested_path)
        break
    else:
        if b"\x00" in prefix:
            raise images.binary_file(requested_path)
        raise SandboxToolError(
            "invalid_encoding",
            f"Could not decode text file with supported encodings: {requested_path}",
            details={"path": requested_path},
        )

    output: dict[str, JsonValue] = {
        "path": str(target),
        "content": "".join(parts),
        "file_size_bytes": file_size_bytes,
        "returned_bytes": returned_bytes,
        "offset": offset,
        "lines_read": lines_read,
        "was_truncated": was_truncated,
    }
    if not encoding.is_unicode:
        output["warnings"] = [
            f"the file is not UTF-8 and reads as {encoding.codec}; edit and"
            " write_file keep that encoding"
        ]
    elif escaped:
        output["warnings"] = [
            f"the file has bytes that are not valid UTF-8 ({escaped} in this read):"
            " they read as U+FFFD, and edit keeps each one where new_string keeps"
            " its U+FFFD"
        ]
    return output, None


def _write_file(
    request: Mapping[str, object],
) -> tuple[dict[str, object], list[filesystem.FileDiffPreviewBlock], str | None]:
    """Write a file atomically; preview and return what it replaced.

    Every ``\\n``, ``\\r\\n`` and ``\\r`` in the content is a line break, and the
    file is written with one line ending: the replaced file's dominant one, or
    the new-file line ending for a new file or one without a line break. The
    replaced text is None for a new file, or one that is binary, not UTF-8 or
    over the previous content byte limit.

    When another writer changed the file after it was read, the result carries
    neither the replaced text nor the preview, which describe the stale read.
    This check is best effort: it misses a writer between the check and the
    replace, and a same-size rewrite within the file system's timestamp
    granularity.
    """
    workspace = get_trusted_workspace(request)
    requested_path = _required_str(request, "path")
    allow_outside = request.get("allow_outside_default_scope") is True
    resolved = path_policy.resolve_file_tool_path(
        workspace,
        requested_path,
        runtime_folders=path_policy.trusted_runtime_folders(request),
        extra_roots=path_policy.get_trusted_extra_roots(request),
        allow_outside_default_scope=allow_outside,
        authorized_path=path_policy.optional_authorized_path(request),
    )
    target = resolved.path
    try:
        content_text = _required_str(request, "content")
        content = content_text.encode("utf-8")
    except UnicodeError as error:
        raise SandboxToolError(
            "invalid_encoding",
            "Content is not valid UTF-8",
            details={"path": requested_path},
        ) from error
    if len(content) > MAX_FILE_BYTES:
        raise SandboxToolError(
            "content_too_large",
            f"Content exceeds the {MAX_FILE_BYTES}-byte limit",
            details={"limit_bytes": MAX_FILE_BYTES, "size_bytes": len(content)},
        )

    if target == resolved.root:
        raise SandboxToolError(
            "invalid_path",
            f"Path is not a file: {target}",
            details={"path": str(target)},
        )
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except (FileExistsError, NotADirectoryError) as error:
        raise SandboxToolError(
            "invalid_path",
            f"Parent path is not a directory: {target.parent}",
            details={"path": str(target.parent)},
        ) from error
    except PermissionError as error:
        raise build_permission_denied(target.parent) from error
    resolved.reject_symbolic_links()
    if target.exists() and not target.is_file():
        raise SandboxToolError(
            "invalid_path",
            f"Path is not a file: {target}",
            details={"path": str(target)},
        )
    file_existed = target.exists()
    newline = (
        line_endings.file_newline(target) if file_existed else None
    ) or line_endings.new_file_newline(
        target,
        sandbox=request.get("sandbox") is True,
        workspace=workspace if resolved.is_temporary or allow_outside else resolved.root,
    )
    content_text = line_endings.from_lf(line_endings.to_lf(content_text), newline)
    encoding = filesystem.existing_encoding(target) if file_existed else text_encodings.UTF8
    if encoding.bom:
        content_text = content_text.removeprefix("\ufeff")
    warnings: list[JsonValue] = []
    try:
        content = encoding.encode(content_text)
    except UnicodeEncodeError as error:
        content = content_text.encode("utf-8")
        warnings.append(
            f"the file was {encoding.codec}, which cannot hold"
            f" {text_encodings.unencodable(error)!r}, so it was written as UTF-8"
        )
    previous_mode: int | None = None
    previous_status: os.stat_result | None = None
    previous_text: str | None = None
    previous_content: str | None = None
    preview_base: str | None = ""
    if file_existed:
        preview_base = None
        with contextlib.suppress(OSError, UnicodeError):
            previous_status = target.stat()
            previous_mode = stat.S_IMODE(previous_status.st_mode)
            if previous_status.st_size <= max(
                filesystem.MAX_FILE_PREVIOUS_CONTENT_BYTES, filesystem.MAX_FILE_DIFF_PREVIEW_BYTES
            ):
                previous_raw = target.read_bytes()
                previous_content = filesystem.replaced_file_text(target, previous_raw)
                previous_text = previous_raw.decode(encoding.codec, errors="replace")
            if previous_status.st_size + len(content) <= filesystem.MAX_FILE_DIFF_PREVIEW_BYTES:
                preview_base = previous_text
    preview_blocks = (
        filesystem.build_file_write_preview_blocks(preview_base, content_text)
        if preview_base is not None
        else []
    )

    temporary_path: str | None = None
    try:
        final_mode = previous_mode
        if final_mode is None and os.name != "nt":
            final_mode = _new_file_mode(target.parent)
        # Created 0600 so no other user can open it before its mode is final.
        descriptor, temporary_path = _create_temporary_file(target.parent, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
            if final_mode is not None:
                _set_descriptor_mode(handle.fileno(), final_mode)
        if os.name == "nt" and previous_mode is not None:
            os.chmod(temporary_path, previous_mode)
        if previous_status is not None and not filesystem.is_same_file(target, previous_status):
            # Another writer changed the file after it was read, so its text is stale.
            previous_content = None
            preview_blocks = []
        os.replace(temporary_path, target)
        temporary_path = None
    except PermissionError as error:
        raise build_permission_denied(target) from error
    finally:
        if temporary_path is not None:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(temporary_path)

    output: dict[str, object] = {
        "path": str(target.resolve(strict=True)),
        "bytes_written": len(content),
        "file_existed": file_existed,
    }
    if warnings:
        output["warnings"] = warnings
    return output, preview_blocks, previous_content


_TEMPORARY_FILE_FLAGS = (
    os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
)


def _create_temporary_file(directory: Path, mode: int) -> tuple[int, str]:
    for _ in range(100):
        # A fixed short name: a prefix of the target's name could push a long name
        # past the filesystem's 255-byte limit.
        path = directory / f"{filesystem.TEMPORARY_FILE_PREFIX}{secrets.token_hex(8)}"
        try:
            return os.open(path, _TEMPORARY_FILE_FLAGS, mode), str(path)
        except FileExistsError:
            continue
    raise FileExistsError(f"Could not create a temporary file in {directory}")


def _new_file_mode(directory: Path) -> int:
    """Return the mode `open()` gives a new file in `directory`.

    Creates an empty file 0666 so the kernel applies the umask and any default
    ACL of `directory`, reads its mode, and removes it. It never holds content.
    """
    descriptor, path = _create_temporary_file(directory, 0o666)
    try:
        return stat.S_IMODE(os.fstat(descriptor).st_mode)
    finally:
        os.close(descriptor)
        with contextlib.suppress(FileNotFoundError):
            os.unlink(path)


def _set_descriptor_mode(descriptor: int, mode: int) -> None:
    # Windows has no `fchmod` and no POSIX modes for other users to read through.
    if os.name != "nt":
        os.fchmod(descriptor, mode)


def _bash(request: Mapping[str, object]) -> SandboxToolResponse:
    workspace = get_trusted_workspace(request)
    command = _required_str(request, "command")
    if "\0" in command:
        raise SandboxToolError("invalid_arguments", "command must not contain NUL")
    timeout_seconds = _positive_int(
        request, "timeout_seconds", default=DEFAULT_BASH_TIMEOUT_SECONDS
    )
    max_output_bytes = _positive_int(request, "max_output_bytes", default=MAX_BASH_OUTPUT_BYTES)
    call_key = _optional_str(request, "call_key")
    timed_out = False
    stopped = False
    output_limit_reached = False
    writers_left = False
    write_errors: set[str] = set()

    windows_shell = _windows_command_shell(request)

    submitted_command = command
    command = _in_command_shell(command, windows_shell)
    command_groups = os.environ.get(COMMAND_GROUPS_ENV) if os.name != "nt" else None
    # A stop that came before the command starts keeps it from starting; the call still answers.
    if _stop_requested:
        return build_bash_tool_response(
            command=submitted_command,
            stdout="",
            stderr="",
            returncode=-1,
            was_truncated=False,
            timed_out=True,
            timeout_seconds=timeout_seconds,
        )
    with contextlib.ExitStack() as files:
        pending_fds: list[int] = []
        readers: dict[int, BinaryIO] = {}
        files.callback(_close_pipe_fds, pending_fds, readers)
        with _starting_command():
            stdout_file, stderr_file = _output_files(files)
            if os.name != "nt":
                pending_fds.extend(os.pipe())
                pending_fds.extend(os.pipe())
            process: subprocess.Popen[bytes] | command_guard.GuardedCommand
            if not pending_fds:
                process = subprocess.Popen(  # noqa: S602
                    command,
                    shell=isinstance(command, str),  # nosec B602 - the model's command
                    cwd=workspace,
                    stdin=subprocess.DEVNULL,
                    env=_command_environment(),
                    stdout=stdout_file,
                    stderr=stderr_file,
                    # `shell=True` hid the console window; an argument list needs the flag, as
                    # background processes pass it, or a helper without a console flashes one.
                    creationflags=process_tree.windows_creation_flags(),
                )
            else:
                # The guard records the call while its command runs, and stops the command at its
                # limit, even once this helper is killed.
                process = command_guard.start(
                    cast(str, command),
                    cwd=str(workspace),
                    env=_command_environment(),
                    stdout=pending_fds[1],
                    stderr=pending_fds[3],
                    timeout_seconds=timeout_seconds,
                    call_key=call_key,
                )
        job = (
            None
            if isinstance(process, command_guard.GuardedCommand)
            else _contain_windows_command(process)
        )
        try:
            if command_groups is not None:
                _record_command_group(command_groups, process.pid)
            if pending_fds:
                for output in (stdout_file, stderr_file):
                    read_end, write_end = pending_fds[0], pending_fds[1]
                    pending_fds.remove(write_end)
                    os.close(write_end)
                    os.set_blocking(read_end, False)
                    pending_fds.remove(read_end)
                    readers[read_end] = output
            forwarder = (
                partial_result_frames.OutputForwarder(
                    {"stdout": stdout_file, "stderr": stderr_file},
                    _PartialResultsToHost(sys.stderr),
                    limit=MAX_PROCESS_OUTPUT_BYTES,
                    known_fields={"command": submitted_command},
                )
                if request.get("partial_results") is True
                else None
            )
            _wait(
                process,
                # A guarded command's guard owns its time limit.
                None if isinstance(process, command_guard.GuardedCommand) else timeout_seconds,
                forwarder,
                (stdout_file, stderr_file),
                readers,
                write_errors,
            )
        except subprocess.TimeoutExpired:
            timed_out = True
            _stop_process_tree(process, job)
        except _OutputLimitError:
            output_limit_reached = True
            _stop_process_tree(process, job)
        except _StopRequestedError:
            # The command runs in a session of its own: a host that stops only the helper's process
            # group would leave it running.
            stopped = True
            _stop_process_tree(process, job)
        except BaseException:
            # A helper that fails while it waits, for example one whose host stopped reading its
            # partial results, leaves no command running without a reader of its result.
            _stop_process_tree(process, job)
            raise
        finally:
            if job is not None:
                with contextlib.suppress(OSError):
                    job.close()
        if isinstance(process, command_guard.GuardedCommand):
            timed_out = timed_out or process.timed_out
            if process.stopped and not output_limit_reached:
                # A stop by the call's key reached the guard: answer and exit as when told to stop.
                stopped = True
                if signal.getsignal(signal.SIGTERM) is _request_stop:
                    _request_stop(signal.SIGTERM, None)
        writers_left = _discard_leftover_output(readers, write_errors)

        stdout, stdout_truncated = _read_output(stdout_file, max_output_bytes)
        stderr, stderr_truncated = _read_output(stderr_file, max_output_bytes)
    if output_limit_reached:
        note = (
            "The command was stopped: its output passed "
            f"{MAX_BASH_CAPTURED_OUTPUT_BYTES // (1024 * 1024)} MiB. Redirect it to a file, and "
            "read parts of that file with `tail` or `grep`."
        )
        stderr = f"{stderr}\n{note}" if stderr else note
    if write_errors:
        note = f"Part of the command's output was not kept: {', '.join(sorted(write_errors))}."
        stderr = f"{stderr}\n{note}" if stderr else note
    if writers_left:
        note = (
            "A background process still writes to the command's output: it keeps running, but its "
            "further output is discarded. Redirect its output to a file, or start it with "
            "process.start, to keep it."
        )
        stderr = f"{stderr}\n{note}" if stderr else note

    return build_bash_tool_response(
        command=submitted_command,
        stdout=stdout,
        stderr=stderr,
        returncode=process.returncode if process.returncode is not None else -1,
        was_truncated=stdout_truncated or stderr_truncated,
        # A host's own limit for the call counts the helper's start too, so it can pass before
        # `timeout_seconds` do: the host then stops the helper, and reads this answer as the
        # call's timeout. `main` marks the answer with the stop's exit code, so a host that did not
        # stop the call at its limit, as when a command killed its helper, does not read it.
        timed_out=timed_out or stopped,
        timeout_seconds=timeout_seconds,
    )


def _output_files(files: contextlib.ExitStack) -> tuple[BinaryIO, BinaryIO]:
    try:
        return files.enter_context(tempfile.TemporaryFile()), files.enter_context(
            tempfile.TemporaryFile()
        )
    except OSError as error:
        if error.errno not in _UNUSABLE_TEMPORARY_DIRECTORY_ERRNOS:
            raise
        raise OutputFilesNotCreatedError(error.errno, error.strerror, error.filename) from error


@contextlib.contextmanager
def _starting_command() -> Iterator[None]:
    """Raise `CommandNotStartedError` for a sandbox that ran out of a resource in the block, which
    sets up and starts a command: the command did not run, so the host may run the call again."""

    try:
        yield
    except OSError as error:
        if error.errno not in _EXHAUSTION_ERRNOS:
            raise
        raise CommandNotStartedError(error.errno, error.strerror, error.filename) from error


def _wait(
    process: "subprocess.Popen[bytes] | command_guard.GuardedCommand",
    timeout_seconds: int | None,
    forwarder: partial_result_frames.OutputForwarder | None,
    outputs: tuple[BinaryIO, ...],
    readers: dict[int, BinaryIO],
    write_errors: set[str],
) -> None:
    """Wait for ``process``, copying ``readers`` into their files and forwarding them when asked.

    Raises ``subprocess.TimeoutExpired`` once ``timeout_seconds``, if any, have passed, and
    ``_OutputLimitError`` once one of ``outputs`` holds more than
    ``MAX_BASH_CAPTURED_OUTPUT_BYTES``.
    """

    pipes = bool(readers)
    deadline = time.monotonic() + timeout_seconds if timeout_seconds is not None else float("inf")
    next_frame = time.monotonic() + partial_result_frames.FRAME_INTERVAL_SECONDS
    while True:
        if _stop_requested:
            raise _StopRequestedError
        interval = min(_OUTPUT_CHECK_INTERVAL_SECONDS, max(deadline - time.monotonic(), 0))
        try:
            if pipes:
                if readers:
                    _copy_output(readers, write_errors, timeout=interval)
                elif process.poll() is None:
                    process.wait(timeout=interval)
                if process.poll() is None:
                    raise subprocess.TimeoutExpired(process.args, interval)
            else:
                process.wait(timeout=interval)
        except subprocess.TimeoutExpired:
            if any(
                os.fstat(output.fileno()).st_size > MAX_BASH_CAPTURED_OUTPUT_BYTES
                for output in outputs
            ):
                raise _OutputLimitError from None
            if forwarder is not None and time.monotonic() >= next_frame:
                forwarder.forward()
                next_frame = time.monotonic() + partial_result_frames.FRAME_INTERVAL_SECONDS
            if time.monotonic() >= deadline:
                raise
            continue
        if forwarder is not None:
            # The command may have written to a pipe between the last copy and its exit.
            _copy_output(readers, write_errors, timeout=0, limit=_PIPE_DRAIN_BYTES)
            forwarder.forward(final=True)
        return


def _copy_output(
    readers: dict[int, BinaryIO],
    write_errors: set[str],
    *,
    timeout: float,
    limit: int | None = None,
) -> None:
    """Copy what ``readers`` hold into their files, up to just past the captured-output limit.

    Waits up to ``timeout`` for the first bytes, and closes and drops a pipe no one writes to any
    more. With ``limit``, reads until each pipe is empty or has given ``limit`` bytes, so a writer
    that never stops cannot hold the call; without it, reads one chunk. Bytes a file cannot take,
    as when the disk is full, are dropped and the reason added to ``write_errors``.
    """

    if not readers:
        return
    ready, _, _ = select.select(list(readers), [], [], timeout)
    for read_end in ready:
        output = readers[read_end]
        given = 0
        while True:
            try:
                data = os.read(read_end, _PIPE_CHUNK_BYTES)
            except BlockingIOError:
                break
            if not data:
                del readers[read_end]
                os.close(read_end)
                break
            given += len(data)
            if os.fstat(output.fileno()).st_size <= MAX_BASH_CAPTURED_OUTPUT_BYTES:
                try:
                    os.write(output.fileno(), data)
                except OSError as error:
                    write_errors.add(error.strerror or type(error).__name__)
            if limit is None or given >= limit:
                break


def _windows_command_shell(request: Mapping[str, object]) -> WindowsCommandShell | None:
    """The Windows shell the Session's command environment names, if it names one.

    `unix`, or no value, leaves the choice to `windows_command_args`.
    """
    value = request.get("command_environment", "unix")
    if value == "git_bash":
        return "git_bash"
    if value == "powershell":
        return "powershell"
    if value != "unix":
        raise ValueError("command_environment must be unix, git_bash, or powershell")
    return None


def _in_command_shell(command: str, windows_shell: WindowsCommandShell | None) -> str | list[str]:
    """Return what `Popen` runs for the command: a line for `/bin/sh`, or arguments.

    On POSIX, `/bin/sh` (which `shell=True` starts) hands the command to bash: `exec`
    replaces it with the resolved shell, so the command runs in bash (when the
    sandbox has it) and its exit status and signals are bash's own. On Windows,
    `shell=True` would run `COMSPEC` (`cmd.exe`), so the arguments start Git Bash or
    PowerShell directly: `windows_shell` when the Session names one, as background
    processes do.
    """
    if os.name == "nt":
        try:
            return windows_command_args(command, windows_shell)
        except FileNotFoundError as error:
            raise SandboxToolError("shell_not_found", str(error)) from error
    return f"exec {shlex.quote(resolve_command_shell())} -c {shlex.quote(command)}"


def _read_output(handle: BinaryIO, limit: int) -> tuple[str, bool]:
    """Read a bash stream as `_read_start_and_end` does, within `_MAX_ENCODED_BASH_STREAM_BYTES`.

    A limit above `MAX_BASH_OUTPUT_BYTES` shrinks until the text fits once encoded, never below
    `MAX_BASH_OUTPUT_BYTES`. Each pass scales the bytes the text kept, not the limit, which a
    stream kept whole can far exceed, and drops at least a sixteenth of them: a stream whose
    encoded size is barely over takes a few passes, not one per byte.
    """

    text, truncated = _read_start_and_end(handle, limit)
    while limit > MAX_BASH_OUTPUT_BYTES:
        encoded_size = len(
            json.dumps(json.dumps(text, ensure_ascii=False), ensure_ascii=False).encode()
        )
        if encoded_size <= _MAX_ENCODED_BASH_STREAM_BYTES:
            break
        kept = min(limit, len(text.encode("utf-8")))
        scaled = min(kept * _MAX_ENCODED_BASH_STREAM_BYTES // encoded_size, kept - kept // 16)
        limit = max(MAX_BASH_OUTPUT_BYTES, scaled)
        text, truncated = _read_start_and_end(handle, limit)
    return text, truncated


def _read_start_and_end(handle: BinaryIO, limit: int) -> tuple[str, bool]:
    """Read ``handle`` whole, or, past ``limit`` bytes, its start and end around a marker.

    Returns the text and whether its middle was left out.
    """

    size = os.fstat(handle.fileno()).st_size
    handle.seek(0)
    if size <= limit:
        return handle.read(size).decode("utf-8", errors="replace"), False
    # An odd limit keeps the extra byte at the end, so every limit keeps exactly `limit` bytes:
    # halving both ends would drop one, and a limit of 1 would keep nothing at all.
    head = limit // 2
    tail = limit - head
    start = handle.read(head)
    handle.seek(size - tail)
    end = handle.read(tail)
    marker = f"\n[... {size - len(start) - len(end)} bytes omitted ...]\n"
    return (start + marker.encode() + end).decode("utf-8", errors="replace"), True


class _OutputLimitError(Exception):
    """A command's stdout or stderr grew past ``MAX_BASH_CAPTURED_OUTPUT_BYTES``."""


class _StopRequestedError(Exception):
    """The helper program was told to stop with SIGTERM while it waited for a command."""


# Whether the helper program was told to stop with SIGTERM while it ran `bash`. Only `main` turns
# SIGTERM into a stop request, so a process that calls the helpers as a library keeps its own signal
# handling. The request is only recorded: the wait for the command checks it and stops the command,
# so the helper still writes its answer whole, whenever the signal came.
_stop_requested = False


def _request_stop(_signum: int, _frame: object) -> None:
    global _stop_requested
    _stop_requested = True


class _PartialResultsToHost:
    """Write partial results to the helper's stderr, and give up once the helper is told to stop.

    A host that stopped the call may no longer read stderr, so a write could wait for ever, and a
    signal does not end it: a write to a pipe that took part of its data goes on without running
    the signal's handler. So each write waits until the pipe takes ``select.PIPE_BUF`` bytes, which
    it then takes without waiting, and checks for a stop between two waits.
    """

    def __init__(self, stream: TextIO) -> None:
        self._stream = stream

    def write(self, text: str) -> int:
        try:
            descriptor = self._stream.fileno()
        except (OSError, io.UnsupportedOperation):
            # Not an OS file, such as a capture in memory: no reader can leave it full.
            return self._stream.write(text)
        # What the stream holds goes first.
        self._stream.flush()
        data = memoryview(text.encode())
        while data:
            if _stop_requested:
                raise _StopRequestedError
            _, writable, _ = select.select([], [descriptor], [], _OUTPUT_CHECK_INTERVAL_SECONDS)
            if writable:
                data = data[os.write(descriptor, data[: select.PIPE_BUF]) :]
        return len(text)

    def flush(self) -> None:
        self._stream.flush()


def _stop_now(_signum: int, _frame: object) -> None:
    raise SystemExit(128 + signal.SIGTERM)


def _discard_leftover_output(readers: dict[int, BinaryIO], write_errors: set[str]) -> bool:
    """Hand the pipes a background process still writes to to a process that discards what it reads.

    Closing them instead would end such a process with SIGPIPE, and a file would grow without the
    captured-output limit. Waits briefly first, for processes still exiting or still applying their
    own redirection to close the pipes. Returns whether one was still written to.
    """

    grace = time.monotonic() + _LEFTOVER_WRITER_GRACE_SECONDS
    while readers and time.monotonic() < grace:
        _copy_output(
            readers, write_errors, timeout=_OUTPUT_CHECK_INTERVAL_SECONDS, limit=_PIPE_DRAIN_BYTES
        )
    left = list(readers)
    if not left:
        return False
    from .processes.backend import helper_python_command  # noqa: PLC0415

    try:
        subprocess.Popen(  # noqa: S603
            helper_python_command("-c", _DISCARD_SOURCE, *map(str, left)),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            pass_fds=left,
            start_new_session=True,
        )
    finally:
        _close_pipe_fds([], readers)
    return True


def _close_pipe_fds(pending_fds: list[int], readers: dict[int, BinaryIO]) -> None:
    while pending_fds:
        with contextlib.suppress(OSError):
            os.close(pending_fds.pop())
    while readers:
        with contextlib.suppress(OSError):
            os.close(readers.popitem()[0])


_DISCARD_SOURCE = """
import os, select, sys
ends = [int(argument) for argument in sys.argv[1:]]
for end in ends:
    os.set_blocking(end, True)
while ends:
    for end in select.select(ends, [], [])[0]:
        if not os.read(end, 65536):
            ends.remove(end)
"""


def _contain_windows_command(process: subprocess.Popen[bytes]) -> "ProcessTreeJob | None":
    try:
        return process_tree.contain(process.pid)
    except BaseException:
        process.kill()
        process.wait()
        raise


def _stop_process_tree(
    process: "subprocess.Popen[bytes] | command_guard.GuardedCommand",
    job: "ProcessTreeJob | None" = None,
) -> None:
    if isinstance(process, command_guard.GuardedCommand):
        process.stop()
        return
    if process.poll() is not None and job is None:
        return
    # `kill` alone ends only the shell: the command's own processes would keep running.
    process_tree.stop_windows_tree(process.pid, job)
    with contextlib.suppress(OSError):
        process.kill()
    with contextlib.suppress(subprocess.TimeoutExpired):
        process.wait(timeout=5)


COMMAND_GROUPS_ENV = "MISTRAL_VIBE_HARNESS_COMMAND_GROUPS"
"""Names a folder where a bash command records its process group, as `<shell group>-<group>`,
which a host that has no container to delete stops when its sandbox ends: what the command left
running in the background. The helper's `bash` tool removes it from its command's environment."""


def _command_environment() -> dict[str, str]:
    environment = {name: value for name, value in os.environ.items() if name != COMMAND_GROUPS_ENV}
    return {**environment, COMMAND_MARKER_ENV: "1"}


def _record_command_group(command_groups: str, group: int) -> None:
    with contextlib.suppress(OSError):
        (Path(command_groups) / f"{os.getpgrp()}-{group}").touch()


def _required_str(request: Mapping[str, object], name: str) -> str:
    value = request.get(name)
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    return value


def _optional_str(request: Mapping[str, object], name: str) -> str | None:
    value = request.get(name)
    if value is not None and not isinstance(value, str):
        raise ValueError(f"{name} must be a string or absent")
    return value


def _nonnegative_int(request: Mapping[str, object], name: str, *, default: int) -> int:
    value = request.get(name, default)
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return value


def _positive_int(request: Mapping[str, object], name: str, *, default: int) -> int:
    value = request.get(name, default)
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _positive_optional_int(request: Mapping[str, object], name: str) -> int | None:
    value = request.get(name)
    if value is None:
        return None
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{name} must be a positive integer or null")
    return value


if __name__ == "__main__":
    raise SystemExit(main())
