"""Native metadata dispatch for the Bashkit Workflow sandbox."""

import base64
import binascii
import io
import json
import locale
import posixpath
import shlex
from typing import Protocol

from pydantic import Field, JsonValue, field_validator

from ....sandbox_helpers import (
    images,
    line_endings,
)
from ....sandbox_helpers.results import (
    SandboxToolError,
    SandboxToolResponse,
    build_sandbox_tool_failure,
    build_sandbox_tool_response,
)
from ...model import RuntimeModel

_DEFAULT_WORKSPACE = "/workspace"
_MAX_FILE_BYTES = 64_000
_SNIFF_BYTES = 4_096
# Bashkit reads a whole file at once, so a larger file is refused before it is loaded.
_MAX_SOURCE_BYTES = 10_000_000
# How much of a file too large to load write_file reads to find its line ending.
_LARGE_FILE_SNIFF_BYTES = 64 * 1_024
_DEFAULT_GREP_EXCLUDE_PATTERNS = (
    ".venv/",
    "venv/",
    ".env/",
    "env/",
    "node_modules/",
    ".git/",
    "__pycache__/",
    ".pytest_cache/",
    ".mypy_cache/",
    ".tox/",
    ".nox/",
    ".coverage/",
    "htmlcov/",
    "dist/",
    "build/",
    ".idea/",
    ".vscode/",
    "*.egg-info",
    "*.pyc",
    "*.pyo",
    "*.pyd",
    ".DS_Store",
    "Thumbs.db",
)


class BashkitExecResult(Protocol):
    stdout: str
    stderr: str
    exit_code: int


class BashkitFileSystem(Protocol):
    def read_file(self, path: str) -> bytes: ...

    def write_file(self, path: str, content: bytes) -> None: ...

    def mkdir(self, path: str, recursive: bool = False) -> None: ...

    def exists(self, path: str) -> bool: ...

    def stat(self, path: str) -> dict[str, JsonValue]: ...


class BashkitInterpreter(Protocol):
    async def execute(self, commands: str) -> BashkitExecResult: ...

    def fs(self) -> BashkitFileSystem: ...


class BashkitNativeResult(RuntimeModel):
    stdout: str
    stderr: str = ""
    exit_code: int = 0
    stdout_truncated: bool = False
    stderr_truncated: bool = False


class _BashArguments(RuntimeModel):
    command: str
    timeout_seconds: int | None = Field(default=None, ge=1)
    # For the user only; never run.
    description: str | None = None


class _ReadFileArguments(RuntimeModel):
    path: str
    offset: int = Field(default=0, ge=0)
    limit: int | None = Field(default=None, ge=1)


class _WriteFileArguments(RuntimeModel):
    path: str
    content: str


class _GrepArguments(RuntimeModel):
    pattern: str
    path: str = "."
    max_matches: int = Field(default=100, gt=0)
    max_output_bytes: int = Field(default=_MAX_FILE_BYTES, gt=0)
    timeout_seconds: int = Field(default=60, gt=0)
    exclude_patterns: list[str] = Field(
        default_factory=lambda: list(_DEFAULT_GREP_EXCLUDE_PATTERNS)
    )
    ignore_files: list[str] = Field(default_factory=lambda: [".vibeignore"])
    use_native_ignore_files: bool = True

    @field_validator("pattern")
    @classmethod
    def _validate_pattern(cls, value: str) -> str:
        pattern = value.strip()
        if not pattern:
            raise ValueError("Empty search pattern provided.")
        return pattern

    @field_validator("path")
    @classmethod
    def _validate_path(cls, value: str) -> str:
        path = value.strip()
        if not path:
            raise ValueError("Path cannot be empty.")
        return path

    @field_validator("exclude_patterns", "ignore_files")
    @classmethod
    def _normalize_paths(cls, values: list[str]) -> list[str]:
        return [value.strip() for value in values if value.strip()]


async def dispatch(
    interpreter: BashkitInterpreter,
    *,
    operation_name: str,
    arguments: dict[str, JsonValue],
    cwd: str,
) -> BashkitNativeResult:
    """Run one SDK-compatible Bashkit operation from its metadata."""

    operation = operation_name.removeprefix("file_system.")
    match operation:
        case "bash":
            parsed = _BashArguments.model_validate(arguments)
            execution = await interpreter.execute(parsed.command)
            error = getattr(execution, "error", None)
            stderr = execution.stderr or ""
            if isinstance(error, str) and error:
                stderr = f"{stderr}{error}" if stderr else error
            exit_code = (
                124
                if isinstance(error, str)
                and any(marker in error.lower() for marker in ("timeout", "timed out"))
                else execution.exit_code
            )
            return BashkitNativeResult(
                stdout=execution.stdout,
                stderr=stderr,
                exit_code=exit_code,
                stdout_truncated=getattr(execution, "stdout_truncated", False) is True,
                stderr_truncated=getattr(execution, "stderr_truncated", False) is True,
            )
        case "read_file":
            parsed = _ReadFileArguments.model_validate(arguments)
            try:
                output = await _read_file(
                    interpreter,
                    path=sandbox_path(parsed.path, cwd),
                    offset=parsed.offset,
                    limit=parsed.limit,
                )
            except SandboxToolError as error:
                output = build_sandbox_tool_response(
                    failure=build_sandbox_tool_failure(
                        error.code, error.message, details=error.details
                    )
                )
        case "write_file":
            parsed = _WriteFileArguments.model_validate(arguments)
            output = await _write_file(
                interpreter,
                path=workspace_path(parsed.path, cwd),
                content=parsed.content,
            )
        case "grep":
            parsed = _GrepArguments.model_validate(arguments)
            output = await _grep(interpreter, parsed, cwd)
        case _:
            return BashkitNativeResult(
                stdout="",
                stderr=f"Unsupported Bashkit tool metadata: {operation_name}",
                exit_code=2,
            )
    return BashkitNativeResult(stdout=json.dumps(output, ensure_ascii=False, separators=(",", ":")))


def workspace_path(path: str, cwd: str) -> str:
    stripped = path.strip()
    if not stripped:
        raise ValueError("Path cannot be empty")
    base = _validate_workspace_path(cwd)
    candidate = stripped if stripped.startswith("/") else posixpath.join(base, stripped)
    return _validate_workspace_path(candidate)


def sandbox_path(path: str, cwd: str) -> str:
    """Resolve a path the model gave against the working directory.

    The path may name anything in the Bashkit filesystem: Bashkit itself refuses what is not
    mounted, and a symlink that leaves a mount.
    """

    stripped = path.strip()
    if not stripped:
        raise ValueError("Path cannot be empty")
    candidate = (
        stripped
        if stripped.startswith("/")
        else posixpath.join(_validate_workspace_path(cwd), stripped)
    )
    return _normalized_absolute_path(candidate)


def _normalized_absolute_path(path: str) -> str:
    if "\0" in path:
        raise ValueError(f"sandbox path cannot contain NUL bytes: {path!r}")
    normalized = posixpath.normpath(path)
    if not normalized.startswith("/"):
        raise ValueError(f"sandbox path must be absolute: {path!r}")
    if ".." in normalized.split("/"):
        raise ValueError(f"sandbox path cannot contain parent traversal: {path!r}")
    return normalized


def _validate_workspace_path(path: str) -> str:
    if not path:
        raise ValueError("sandbox path cannot be empty")
    normalized = _normalized_absolute_path(path)
    if normalized != _DEFAULT_WORKSPACE and not normalized.startswith(f"{_DEFAULT_WORKSPACE}/"):
        raise ValueError(f"sandbox path {path!r} escapes workspace {_DEFAULT_WORKSPACE!r}")
    return normalized


async def _read_file(
    interpreter: BashkitInterpreter,
    *,
    path: str,
    offset: int,
    limit: int | None,
) -> dict[str, JsonValue] | SandboxToolResponse:
    """Read a text file as its output, or an image as the sandbox helper's whole response."""
    filesystem = interpreter.fs()
    try:
        metadata = filesystem.stat(path)
    except RuntimeError as error:
        raise ValueError(f"File not found at: {path}") from error
    if metadata.get("file_type") == "directory":
        raise ValueError(f"Path is a directory, not a file: {path}")
    size = metadata.get("size")
    if isinstance(size, int) and size > _MAX_SOURCE_BYTES:
        start = await _read_file_start(interpreter, path)
        if start is not None and images.image_mime_type(start) is not None:
            raise images.image_too_large(path, size)
        if start is not None and images.is_binary(start):
            raise images.binary_file(path)
        raise ValueError(
            f"File is too large for read_file ({size} bytes, limit {_MAX_SOURCE_BYTES}): {path}. "
            "Read a part of it with bash, for example: sed -n '1,200p' FILE"
        )
    try:
        raw = filesystem.read_file(path)
    except RuntimeError as error:
        raise ValueError(f"Error reading {path}: {error}") from error

    mime_type = images.image_mime_type(raw)
    if mime_type is not None:
        if len(raw) > images.MAX_IMAGE_BYTES:
            raise images.image_too_large(path, len(raw))
        output, content = images.image_read(path, raw, mime_type)
        return build_sandbox_tool_response(output=output, content=content)
    encodings = _candidate_encodings(raw[:_SNIFF_BYTES])
    if images.is_binary(raw[:_SNIFF_BYTES]):
        raise images.binary_file(path)
    for encoding in encodings:
        try:
            text = raw.decode(encoding)
        except UnicodeDecodeError:
            continue
        content, was_truncated = _read_content(text, offset=offset, limit=limit)
        return {
            "path": path,
            "content": content,
            "file_size_bytes": len(raw),
            "returned_bytes": len(content.encode("utf-8")),
            "offset": offset,
            "lines_read": len(content.splitlines()),
            "was_truncated": was_truncated,
        }
    raise ValueError(f"Could not decode text file with supported encodings: {path}")


def _candidate_encodings(raw: bytes) -> list[str]:
    bom_encoding = (
        "utf-8-sig"
        if raw.startswith(b"\xef\xbb\xbf")
        else "utf-32"
        if raw.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff"))
        else "utf-16"
        if raw.startswith((b"\xff\xfe", b"\xfe\xff"))
        else None
    )
    return list(
        dict.fromkeys(
            encoding
            for encoding in (
                bom_encoding,
                "utf-8",
                locale.getpreferredencoding(False),
                "cp1252",
                "latin-1",
            )
            if encoding
        )
    )


def _read_content(
    text: str,
    *,
    offset: int,
    limit: int | None,
) -> tuple[str, bool]:
    parts: list[str] = []
    bytes_written = 0
    seen = 0
    yielded = 0
    # newline="" splits lines as reading the file did, and keeps each line ending unchanged.
    for line in io.StringIO(text, newline=""):
        if seen < offset:
            seen += 1
            continue
        if limit is not None and yielded >= limit:
            break
        line_bytes = len(line.encode("utf-8"))
        if bytes_written + line_bytes <= _MAX_FILE_BYTES:
            parts.append(line)
            bytes_written += line_bytes
            yielded += 1
            continue
        truncated = line.encode("utf-8")[: _MAX_FILE_BYTES - bytes_written].decode(
            "utf-8", errors="ignore"
        )
        if truncated:
            parts.append(truncated)
        return "".join(parts), True
    return "".join(parts), False


async def _write_file(
    interpreter: BashkitInterpreter,
    *,
    path: str,
    content: str,
) -> dict[str, JsonValue]:
    """Create or replace a file.

    Every ``\\n``, ``\\r\\n`` and ``\\r`` in ``content`` is a line break, and the
    file is written with one line ending: the replaced file's dominant one, or
    ``\\n`` for a new file or one without a line break.
    """
    if len(content.encode("utf-8")) > _MAX_FILE_BYTES:
        raise ValueError(f"Content exceeds {_MAX_FILE_BYTES} bytes limit")
    filesystem = interpreter.fs()
    file_existed = filesystem.exists(path)
    newline = None
    if file_existed:
        metadata = filesystem.stat(path)
        if metadata["file_type"] == "directory":
            raise ValueError(f"Path is a directory, not a file: {path}")
        newline = await _existing_newline(interpreter, path, metadata)
    content_bytes = line_endings.from_lf(line_endings.to_lf(content), newline or "\n").encode(
        "utf-8"
    )
    filesystem.mkdir(posixpath.dirname(path), recursive=True)
    filesystem.write_file(path, content_bytes)
    return {
        "path": path,
        "bytes_written": len(content_bytes),
        "file_existed": file_existed,
    }


async def _existing_newline(
    interpreter: BashkitInterpreter, path: str, metadata: dict[str, JsonValue]
) -> str | None:
    """The dominant line ending of the file at ``path``, if it can be read.

    Bashkit's filesystem reads a whole file at once, so only the start of a file
    too large to load is read, through ``head``.
    """
    size = metadata.get("size")
    if isinstance(size, int) and size > _MAX_SOURCE_BYTES:
        start = await _read_file_start(interpreter, path)
        if start is None:
            return None
        return line_endings.sniff_newline(io.BytesIO(start).read, limit=_LARGE_FILE_SNIFF_BYTES)
    try:
        raw = interpreter.fs().read_file(path)
    except RuntimeError:
        return None
    return line_endings.sniff_newline(io.BytesIO(raw).read)


async def _read_file_start(interpreter: BashkitInterpreter, path: str) -> bytes | None:
    execution = await interpreter.execute(
        f"head -c {_LARGE_FILE_SNIFF_BYTES + 4} -- {shlex.quote(path)} | base64 -w0"
    )
    if execution.exit_code != 0 or execution.stderr:
        return None
    try:
        return base64.b64decode(execution.stdout, validate=True)
    except binascii.Error:
        return None


async def _grep(
    interpreter: BashkitInterpreter,
    arguments: _GrepArguments,
    cwd: str,
) -> dict[str, JsonValue]:
    command = [
        "rg",
        "--line-number",
        "--no-heading",
        "--with-filename",
        "--smart-case",
        "--no-binary",
        "--max-count",
        str(arguments.max_matches + 1),
    ]
    if not arguments.use_native_ignore_files:
        command.append("--no-ignore")
    filesystem = interpreter.fs()
    for ignore_file in arguments.ignore_files:
        resolved_ignore_file = workspace_path(ignore_file, cwd)
        if filesystem.exists(resolved_ignore_file):
            command.extend(["--ignore-file", resolved_ignore_file])
    for pattern in arguments.exclude_patterns:
        excluded = f"{pattern.rstrip('/')}/*" if pattern.endswith("/") else pattern
        command.extend(["--glob", f"!{excluded}"])
    command.extend(["--", arguments.pattern, sandbox_path(arguments.path, cwd)])
    execution = await interpreter.execute(" ".join(shlex.quote(part) for part in command))
    if execution.exit_code not in {0, 1}:
        error = execution.stderr or getattr(execution, "error", None)
        raise ValueError(
            f"grep error: {error or f'Process exited with code {execution.exit_code}'}"
        )
    lines = execution.stdout.splitlines()
    selected = lines[: arguments.max_matches]
    output = bytearray()
    emitted = 0
    for line in selected:
        chunk = line.encode("utf-8") if emitted == 0 else b"\n" + line.encode("utf-8")
        if len(output) + len(chunk) > arguments.max_output_bytes:
            break
        output.extend(chunk)
        emitted += 1
    return {
        "matches": output.decode("utf-8", errors="ignore"),
        "match_count": emitted,
        "was_truncated": len(lines) > arguments.max_matches or emitted < len(selected),
    }
