"""Shared exact-edit behavior for local and managed sandboxes.

The module uses only the Python standard library so the Runtime can inject the
same implementation into a managed sandbox without installing the Harness
wheel there.
"""

import codecs
import contextlib
import json
import os
import re
import secrets
import stat
import tempfile
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import BinaryIO, TypedDict

from .line_endings import (
    MAX_NEWLINE_SNIFF_BYTES,
    dominant_newline,
    edit_strings_to_lf,
    new_file_newline,
    replace_passages,
    to_lf,
)
from .path_policy import (
    ResolvedFileToolPath,
    get_trusted_extra_roots,
    optional_authorized_path,
    resolve_file_tool_path,
    trusted_runtime_folders,
)
from .results import JsonValue, SandboxToolError, build_permission_denied
from .text_encodings import (
    UTF8,
    TextEncoding,
    candidate_encodings,
    count_escaped,
    shown,
    unencodable,
)
from .workspace import get_trusted_workspace

MAX_EDIT_FILE_BYTES = 512 * 1024 * 1024
MAX_FILE_DIFF_PREVIEW_BLOCKS = 64
MAX_FILE_DIFF_PREVIEW_LINES = 512
MAX_FILE_DIFF_PREVIEW_BYTES = 64_000
# Bound on the replaced file text a write or an edit carries. It matches the
# local runtime's MAX_WRITE_PREVIOUS_CONTENT_BYTES.
MAX_FILE_PREVIOUS_CONTENT_BYTES = 64_000
SNIFF_BYTES = 4_096
# Bounds on the hint of a failed edit. They match the Vibe CLI's sandbox helper,
# so the model sees the same hint on both hosts.
_EDIT_HINT_MAX_LINES = 8
_EDIT_HINT_MAX_CHARS = 400
_EDIT_HINT_MAX_MATCH_LINES = 5
_EDIT_HINT_MIN_SIMILARITY = 0.6
# The closest-match search reads the file twice in one pass; above this many
# characters it is skipped, so a miss in a huge file still fails fast.
_EDIT_HINT_MAX_SCANNED_CHARS = 2_000_000
_REREAD_HINT = "read the file again and copy old_string exactly"
_EDIT_HINT_RERANKED_WINDOWS = 5
_EDIT_HINT_PIECE_CHARS = 3
_EDIT_HINT_SHIFTED_LINE_WEIGHT = 0.9
# Short and independent of the target's name, so a target whose name fills the
# filesystem's 255-byte limit can still be written atomically.
TEMPORARY_FILE_PREFIX = ".vibe-write-"

_LINE_BREAK = re.compile(r"\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]")


class FileDiffPreviewBlock(TypedDict):
    old_start_line: int
    new_start_line: int
    old_lines: list[str]
    new_lines: list[str]


def build_file_write_preview_blocks(
    old_content: str,
    new_content: str,
) -> list[FileDiffPreviewBlock]:
    if old_content == new_content:
        return []
    if not old_content:
        new_lines = new_content.splitlines(keepends=True)
        preview: FileDiffPreviewBlock = {
            "old_start_line": 1,
            "new_start_line": 1,
            "old_lines": [],
            "new_lines": new_lines,
        }
        if (
            len(new_lines) > MAX_FILE_DIFF_PREVIEW_LINES
            or _preview_blocks_bytes([preview]) > MAX_FILE_DIFF_PREVIEW_BYTES
        ):
            return []
        return [preview]

    _, _, previews, _ = _replace_and_preview_changed_lines(
        old_content,
        old_content,
        new_content,
        1,
        remaining_blocks=MAX_FILE_DIFF_PREVIEW_BLOCKS,
        remaining_lines=MAX_FILE_DIFF_PREVIEW_LINES,
        remaining_bytes=MAX_FILE_DIFF_PREVIEW_BYTES - 2,
        has_existing_previews=False,
    )
    return previews


def edit(
    request: Mapping[str, object],
) -> tuple[dict[str, object], list[FileDiffPreviewBlock], str | None]:
    """Apply one exact replacement, then atomically replace the file.

    The strings and the file match with their line endings read as ``\\n``, so
    an edit written with either ``\\n`` or ``\\r\\n`` edits a CRLF file. Only
    the replaced passages are rewritten, with the line endings
    :func:`replace_passages` picks; a file without a line break falls back to
    the new-file line ending. Also returns the text the edit replaced, as
    :func:`_replaced_text` carries it.
    """
    workspace = get_trusted_workspace(request)
    allow_outside = request.get("allow_outside_default_scope") is True
    resolved = resolve_file_tool_path(
        workspace,
        _required_nonempty_str(request, "file_path"),
        runtime_folders=trusted_runtime_folders(request),
        extra_roots=get_trusted_extra_roots(request),
        allow_outside_default_scope=allow_outside,
        authorized_path=optional_authorized_path(request),
    )
    target = resolved.path
    raw_old_string = _required_str(request, "old_string")
    raw_new_string = _required_str(request, "new_string")
    try:
        raw_new_string.encode("utf-8")
    except UnicodeEncodeError as error:
        raise SandboxToolError(
            "invalid_encoding",
            "new_string is not valid UTF-8",
            details={"path": str(target)},
        ) from error
    if not raw_old_string.removesuffix("\r"):
        raise SandboxToolError("invalid_arguments", "old_string cannot be empty")
    old_string, new_string = edit_strings_to_lf(raw_old_string, raw_new_string)
    replace_all = _optional_bool(request, "replace_all", default=False)
    sandbox = _optional_bool(request, "sandbox", default=False)

    if target == resolved.root:
        raise SandboxToolError(
            "invalid_path",
            f"Path is a directory, not a file: {target}",
            details={"path": str(target)},
        )

    with _open_parent_directory(resolved, target) as parent_fd:
        raw, opened_status = _read_regular_file(target, parent_fd=parent_fd)
        decoded, encoding = _decode_text(target, raw)
        original = to_lf(shown(decoded))
        if old_string == new_string:
            raise SandboxToolError(
                "invalid_arguments",
                "old_string and new_string must differ",
            )
        matches = original.count(old_string)
        if matches == 0:
            hint, closest_line = not_found_hint(original, old_string)
            details: dict[str, JsonValue] = {"path": str(target)}
            if closest_line is not None:
                details["closest_line"] = closest_line
            raise SandboxToolError(
                "edit_failed",
                f"old_string not found in {target}; {hint}",
                details=details,
            )
        if matches > 1 and not replace_all:
            match_lines = _match_start_lines(original, old_string)
            listed = ", ".join(str(line) for line in match_lines)
            if matches > len(match_lines):
                listed += f" and {matches - len(match_lines)} more"
            raise SandboxToolError(
                "edit_failed",
                f"old_string is not unique; found {matches} matches in {target} "
                f"at lines {listed}. Add surrounding lines to old_string to pick one, or set "
                "replace_all to replace every match",
                details={
                    "path": str(target),
                    "matches": matches,
                    "match_lines": [*match_lines],
                },
            )

        updated, lines_changed, preview_blocks, preview_truncated = (
            _replace_and_preview_changed_lines(
                original,
                old_string,
                new_string,
                matches if replace_all else 1,
                remaining_blocks=MAX_FILE_DIFF_PREVIEW_BLOCKS,
                remaining_lines=MAX_FILE_DIFF_PREVIEW_LINES,
                remaining_bytes=MAX_FILE_DIFF_PREVIEW_BYTES - 2,
                has_existing_previews=False,
            )
        )

        warnings: list[str] = []
        if updated == original:
            preview_blocks = []
            warnings.append("the edit leaves the file unchanged")
        else:
            if preview_truncated:
                warnings.append("edit preview truncated because the diff exceeds preview limits")
            default_newline = dominant_newline(decoded) or new_file_newline(
                target,
                sandbox=sandbox,
                workspace=workspace if resolved.is_temporary or allow_outside else resolved.root,
            )
            written, _ = replace_passages(
                decoded, old_string, new_string, matches if replace_all else 1, default_newline
            )
            preview_blocks = _with_written_lines(preview_blocks, shown(decoded), shown(written))
            try:
                encoded = encoding.encode(written)
            except UnicodeEncodeError as error:
                raise SandboxToolError(
                    "invalid_encoding",
                    f"{target} is encoded as {encoding.codec}, which cannot hold"
                    f" {unencodable(error)!r} from new_string. Use characters"
                    f" {encoding.codec} can hold, or convert the file to UTF-8 first"
                    " (for example with iconv)",
                    details={"path": str(target), "encoding": encoding.codec},
                ) from error
            _atomic_write_bytes(
                target,
                encoded,
                mode=stat.S_IMODE(opened_status.st_mode),
                expected_status=opened_status,
                parent_fd=parent_fd,
            )
            escaped = count_escaped(decoded)
            dropped = escaped - count_escaped(written)
            if dropped:
                warnings.append(
                    "bytes that are not valid UTF-8 were in the replaced text and new_string"
                    f" did not keep them as U+FFFD, so they were dropped ({dropped})"
                )
            elif escaped:
                warnings.append(
                    f"the file has bytes that are not valid UTF-8 ({escaped}): the edit"
                    " kept them as they are"
                )
    return (
        {
            "file": str(target),
            "lines_changed": lines_changed,
            "warnings": warnings,
        },
        preview_blocks,
        _replaced_text(raw, decoded, encoding),
    )


def _replaced_text(raw: bytes, decoded: str, encoding: TextEncoding) -> str | None:
    """The file's text before an edit, so a reader can restore it exactly.

    Carried only when it fits the previous content byte limit and encoding it
    as UTF-8 gives back the file's bytes: other codecs carry nothing. utf-8-sig
    strips the BOM when decoding, so it is put back. The text is the decoded
    file, not its LF form, so it keeps the file's line endings.
    """
    if len(raw) > MAX_FILE_PREVIOUS_CONTENT_BYTES or count_escaped(decoded):
        return None
    if encoding.codec == "utf-8":
        return decoded
    if encoding.codec == "utf-8-sig":
        return "\ufeff" + decoded
    return None


def replaced_file_text(path: Path, raw: bytes) -> str | None:
    """The text of a file about to be replaced, as :func:`_replaced_text` carries it.

    A binary file carries nothing, even when its bytes are valid UTF-8.
    """
    try:
        decoded, encoding = _decode_text(path, raw)
    except SandboxToolError:
        return None
    return _replaced_text(raw, decoded, encoding)


def is_same_file(target: Path, expected_status: os.stat_result) -> bool:
    """Whether ``target`` is still the regular file ``expected_status`` describes."""
    try:
        _assert_same_file(target, expected_status=expected_status, parent_fd=None)
    except (SandboxToolError, OSError):
        return False
    return True


def _with_written_lines(
    blocks: list[FileDiffPreviewBlock], before: str, after: str
) -> list[FileDiffPreviewBlock]:
    """``blocks``, computed on the LF texts, with each line as the file holds
    it, so a reader that splices them back restores the file's line endings.

    Reading a text as LF keeps its line count, so line numbers carry over.
    """
    if not blocks:
        return blocks
    before_lines = before.splitlines(keepends=True)
    after_lines = after.splitlines(keepends=True)
    return [
        {
            **block,
            "old_lines": _lines_at(before_lines, block["old_start_line"], block["old_lines"]),
            "new_lines": _lines_at(after_lines, block["new_start_line"], block["new_lines"]),
        }
        for block in blocks
    ]


def _lines_at(lines: list[str], start_line: int, block_lines: list[str]) -> list[str]:
    return lines[start_line - 1 : start_line - 1 + len(block_lines)] if block_lines else []


@contextlib.contextmanager
def _open_parent_directory(
    resolved: ResolvedFileToolPath,
    target: Path,
) -> Iterator[int | None]:
    """Anchor an edit to its trusted root when directory-relative I/O is available."""
    if os.name == "nt" or os.open not in os.supports_dir_fd:
        yield None
        return

    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        directory_fd = os.open(resolved.root, flags)
    except PermissionError as error:
        raise build_permission_denied(target.parent) from error
    try:
        for part in target.parent.relative_to(resolved.root).parts:
            try:
                next_fd = os.open(part, flags, dir_fd=directory_fd)
            except (FileNotFoundError, NotADirectoryError) as error:
                raise SandboxToolError(
                    "invalid_path",
                    f"Path contains an unsafe directory: {target.parent}",
                    details={"path": str(target.parent)},
                ) from error
            except PermissionError as error:
                raise build_permission_denied(target.parent) from error
            os.close(directory_fd)
            directory_fd = next_fd
        yield directory_fd
    finally:
        os.close(directory_fd)


def _read_regular_file(target: Path, *, parent_fd: int | None) -> tuple[bytes, os.stat_result]:
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        file_descriptor = (
            os.open(target.name, flags, dir_fd=parent_fd)
            if parent_fd is not None
            else os.open(target, flags)
        )
        with os.fdopen(file_descriptor, "rb") as handle:
            opened_status = os.fstat(handle.fileno())
            if not stat.S_ISREG(opened_status.st_mode):
                raise SandboxToolError(
                    "invalid_path",
                    f"Path is not a regular file: {target}",
                    details={"path": str(target)},
                )
            if opened_status.st_size > MAX_EDIT_FILE_BYTES:
                raise SandboxToolError(
                    "content_too_large",
                    f"File exceeds {MAX_EDIT_FILE_BYTES} byte edit limit: {target}",
                    details={
                        "path": str(target),
                        "limit_bytes": MAX_EDIT_FILE_BYTES,
                        "size_bytes": opened_status.st_size,
                    },
                )
            raw = handle.read(MAX_EDIT_FILE_BYTES + 1)
    except FileNotFoundError as error:
        raise SandboxToolError(
            "missing_file",
            f"File not found at: {target}",
            details={"path": str(target)},
        ) from error
    except IsADirectoryError as error:
        raise SandboxToolError(
            "invalid_path",
            f"Path is a directory, not a file: {target}",
            details={"path": str(target)},
        ) from error
    except PermissionError as error:
        raise build_permission_denied(target) from error
    if len(raw) > MAX_EDIT_FILE_BYTES:
        raise SandboxToolError(
            "content_too_large",
            f"File exceeds {MAX_EDIT_FILE_BYTES} byte edit limit: {target}",
            details={
                "path": str(target),
                "limit_bytes": MAX_EDIT_FILE_BYTES,
                "size_bytes": len(raw),
            },
        )
    return raw, opened_status


def not_found_hint(text: str, old_str: str) -> tuple[str, int | None]:
    """Explain a missing ``old_str``, counting lines as edit previews do.

    Texts over the scanned-size limit get the reread hint before they are
    split into lines or normalized, so a failed edit on a huge file makes no
    copies of it.
    """
    if len(text) + len(old_str) > _EDIT_HINT_MAX_SCANNED_CHARS:
        return _REREAD_HINT, None
    return _missing_old_str_hint(
        text.splitlines(keepends=True), old_str.splitlines(keepends=True) or [""]
    )


def _missing_old_str_hint(lines: list[str], wanted: list[str]) -> tuple[str, int | None]:
    """Say where the text ``wanted`` was probably meant to match is in ``lines``.

    Both take whole lines with their line breaks. Returns the hint and the
    1-based line it points at, if any: lines equal to ``wanted`` but for
    whitespace, else the most similar region, if it is at least
    60% similar. The Vibe CLI and agents_sdk sandbox helpers carry this same
    code, so the model sees the same hint on both hosts.
    """
    match = _whitespace_insensitive_match(lines, wanted)
    if match is not None:
        start, count = match
        snippet = _edit_hint_snippet(lines[start - 1 : start - 1 + count])
        return (
            f"the text at line {start} differs from it only in whitespace or "
            f"indentation. Copy it exactly, including indentation:\n{snippet}",
            start,
        )
    closest = _closest_match(lines, wanted)
    if closest is None:
        return _REREAD_HINT, None
    start, count, similarity = closest
    snippet = _edit_hint_snippet(lines[start - 1 : start - 1 + count])
    # Capped at 99%, so a region that differs never reads as 100% similar.
    percent = min(round(similarity * 100), 99)
    return f"the closest match ({percent}% similar) starts at line {start}:\n{snippet}", start


def _whitespace_insensitive_match(lines: list[str], wanted: list[str]) -> tuple[int, int] | None:
    """Return the line where ``wanted`` matches whole lines once whitespace
    runs are collapsed and every line is stripped, and how many lines it spans.
    """
    needle = [" ".join(line.split()) for line in wanted]
    while needle and not needle[0]:
        needle.pop(0)
    while needle and not needle[-1]:
        needle.pop()
    if not needle:
        return None
    # Both ends are newlines, so the match covers whole lines only.
    haystack = "\n" + "\n".join(" ".join(line.split()) for line in lines) + "\n"
    found = haystack.find("\n" + "\n".join(needle) + "\n")
    if found < 0:
        return None
    return haystack.count("\n", 0, found) + 1, len(needle)


def _closest_match(lines: list[str], wanted: list[str]) -> tuple[int, int, float] | None:
    """Return the start line, line count and similarity of the region most
    like ``wanted``, if any reaches the similarity floor.

    Similarity counts shared three-character pieces of the stripped lines, so
    indentation does not matter. One pass slides the window over the file,
    adding the line that enters and removing the line that leaves, so the cost
    grows with the file's length only. The few best windows are then ranked
    again with each line compared to its counterpart (or, at a discount, the
    line next to it), which settles windows that differ by one line. The region
    also takes in the lines that the first and last lines of ``wanted`` matched,
    so a line old_str drops at either end is quoted too. Both texts count toward
    the scanned-size limit, so a huge old_str is not split into pieces either.
    """
    line_count = len(wanted)
    scanned = sum(map(len, lines)) + sum(map(len, wanted))
    if len(lines) < line_count or scanned > _EDIT_HINT_MAX_SCANNED_CHARS:
        return None
    # Each distinct piece is stored once, so a piece costs a list slot only.
    canonical: dict[str, str] = {}
    wanted_pieces = [_line_pieces(line, canonical) for line in wanted]
    scores = _window_scores(lines, wanted_pieces, canonical)
    best: tuple[int, int, float] | None = None
    candidates = sorted(range(len(scores)), key=lambda start: (-scores[start], start))
    line_pieces: dict[int, list[str]] = {}
    for start in candidates[:_EDIT_HINT_RERANKED_WINDOWS]:
        matches = [
            _aligned_similarity(lines, start + offset, pieces, line_pieces, canonical)
            for offset, pieces in enumerate(wanted_pieces)
        ]
        similarity = (scores[start] + sum(score for score, _ in matches) / line_count) / 2
        if similarity >= _EDIT_HINT_MIN_SIMILARITY and (best is None or similarity > best[2]):
            first = min(start, matches[0][1])
            last = max(start + line_count - 1, matches[-1][1])
            best = (first + 1, last - first + 1, similarity)
    return best


def _window_scores(
    lines: list[str], wanted_pieces: list[list[str]], canonical: dict[str, str]
) -> list[float]:
    """Return how many pieces each run of ``len(wanted_pieces)`` lines shares
    with ``wanted_pieces``, as a Dice score, in one pass over ``lines``.
    """
    line_count = len(wanted_pieces)
    limits: dict[str, int] = {}
    for pieces in wanted_pieces:
        for piece in pieces:
            limits[piece] = limits.get(piece, 0) + 1
    wanted_total = sum(map(len, wanted_pieces))
    held: dict[str, int] = {}
    shared = 0
    total = 0
    scores: list[float] = []
    for index, line in enumerate(lines):
        for piece in _line_pieces(line, canonical):
            total += 1
            limit = limits.get(piece, 0)
            if limit:
                count = held.get(piece, 0)
                if count < limit:
                    shared += 1
                held[piece] = count + 1
        if index >= line_count:
            for piece in _line_pieces(lines[index - line_count], canonical):
                total -= 1
                limit = limits.get(piece, 0)
                if limit:
                    count = held[piece] - 1
                    held[piece] = count
                    if count < limit:
                        shared -= 1
        if index >= line_count - 1:
            scores.append(2 * shared / (total + wanted_total))
    return scores


def _aligned_similarity(
    lines: list[str],
    index: int,
    wanted: list[str],
    line_pieces: dict[int, list[str]],
    canonical: dict[str, str],
) -> tuple[float, int]:
    """Return how like ``wanted`` the line at ``index`` is, or the line above
    or below it at a discount, and which line that is, so a line that old_str
    drops or adds does not misalign every line after it, and a window in place
    still wins a tie.
    """
    best = (0.0, index)
    for at in range(max(index - 1, 0), min(index + 2, len(lines))):
        weight = 1.0 if at == index else _EDIT_HINT_SHIFTED_LINE_WEIGHT
        pieces = line_pieces.get(at)
        if pieces is None:
            pieces = line_pieces[at] = _line_pieces(lines[at], canonical)
        score = weight * _piece_similarity(pieces, wanted)
        if score > best[0]:
            best = (score, at)
    return best


def _line_pieces(line: str, canonical: dict[str, str]) -> list[str]:
    content = line.strip()
    if len(content) < _EDIT_HINT_PIECE_CHARS:
        return [canonical.setdefault(content, content)]
    return [
        canonical.setdefault(piece, piece)
        for piece in (
            content[index : index + _EDIT_HINT_PIECE_CHARS]
            for index in range(len(content) - _EDIT_HINT_PIECE_CHARS + 1)
        )
    ]


def _piece_similarity(left: list[str], right: list[str]) -> float:
    counts: dict[str, int] = {}
    for piece in left:
        counts[piece] = counts.get(piece, 0) + 1
    shared = 0
    for piece in right:
        count = counts.get(piece, 0)
        if count:
            counts[piece] = count - 1
            shared += 1
    return 2 * shared / (len(left) + len(right))


def _edit_hint_snippet(lines: list[str]) -> str:
    snippet = "".join(lines[:_EDIT_HINT_MAX_LINES]).rstrip("\n")
    truncated = len(lines) > _EDIT_HINT_MAX_LINES
    if len(snippet) > _EDIT_HINT_MAX_CHARS:
        snippet = snippet[:_EDIT_HINT_MAX_CHARS]
        truncated = True
    return f"{snippet}\n[...]" if truncated else snippet


def _match_start_lines(text: str, old_str: str) -> list[int]:
    starts: list[int] = []
    position = text.find(old_str)
    while position != -1 and len(starts) < _EDIT_HINT_MAX_MATCH_LINES:
        starts.append(len(_LINE_BREAK.findall(text, 0, position)) + 1)
        position = text.find(old_str, position + len(old_str))
    return starts


def _decode_text(path: Path, raw: bytes) -> tuple[str, TextEncoding]:
    for encoding in candidate_encodings(
        raw[:MAX_NEWLINE_SNIFF_BYTES],
        lookahead=raw[MAX_NEWLINE_SNIFF_BYTES : MAX_NEWLINE_SNIFF_BYTES + 3],
    ):
        try:
            content = raw.decode(encoding.codec, errors=encoding.errors)
        except UnicodeDecodeError:
            continue
        if has_control_characters(content):
            raise SandboxToolError(
                "invalid_encoding",
                f"Binary files are not supported: {path}",
                details={"path": str(path)},
            )
        if encoding.codec not in {"utf-16", "utf-32"} and b"\x00" in raw:
            raise SandboxToolError(
                "invalid_encoding",
                f"Binary files are not supported: {path}",
                details={"path": str(path)},
            )
        return content, encoding
    raise SandboxToolError(
        "invalid_encoding",
        f"Could not decode text file with supported encodings: {path}",
        details={"path": str(path)},
    )


def has_control_characters(text: str) -> bool:
    return any(
        character not in "\t\n\r\v\f\x1c\x1d\x1e\x85"
        and (ord(character) < 32 or 127 <= ord(character) <= 159)
        for character in text
    )


def existing_encoding(path: Path) -> TextEncoding:
    try:
        with path.open("rb") as handle:
            prefix = handle.read(MAX_NEWLINE_SNIFF_BYTES)
            lookahead = handle.read(3) if len(prefix) == MAX_NEWLINE_SNIFF_BYTES else b""
    except OSError:
        return UTF8
    return sniff_encoding(prefix, lookahead=lookahead)


def sniff_encoding(prefix: bytes, *, lookahead: bytes = b"") -> TextEncoding:
    for encoding in candidate_encodings(prefix, lookahead=lookahead):
        decoder = codecs.getincrementaldecoder(encoding.codec)(encoding.errors)
        try:
            decoder.decode(prefix, final=not lookahead)
        except UnicodeDecodeError:
            continue
        if encoding.codec not in {"utf-16", "utf-32"} and b"\x00" in prefix[:SNIFF_BYTES]:
            return UTF8
        return encoding._replace(errors="strict")
    return UTF8


def _replace_and_preview_changed_lines(
    content: str,
    old_str: str,
    new_str: str,
    count: int,
    *,
    remaining_blocks: int,
    remaining_lines: int,
    remaining_bytes: int,
    has_existing_previews: bool,
) -> tuple[str, int, list[FileDiffPreviewBlock], bool]:
    common_prefix_length = 0
    for old_character, new_character in zip(old_str, new_str, strict=False):
        if old_character != new_character:
            break
        common_prefix_length += 1

    common_suffix_length = 0
    max_common_suffix = min(len(old_str), len(new_str)) - common_prefix_length
    while (
        common_suffix_length < max_common_suffix
        and old_str[-common_suffix_length - 1] == new_str[-common_suffix_length - 1]
    ):
        common_suffix_length += 1

    old_change_end = len(old_str) - common_suffix_length
    new_change_end = len(new_str) - common_suffix_length
    updated = content.replace(old_str, new_str, count)
    old_spans = _change_spans(
        content,
        old_str,
        count,
        common_prefix_length,
        old_change_end,
        0,
    )
    new_spans = _change_spans(
        content,
        old_str,
        count,
        common_prefix_length,
        new_change_end,
        len(new_str) - len(old_str),
    )
    windows: list[tuple[int, int, int, int]] = []
    for (old_start, old_end), (new_start, new_end) in zip(
        _line_windows(content, old_spans),
        _line_windows(updated, new_spans),
        strict=True,
    ):
        if windows and old_start <= windows[-1][1] and new_start <= windows[-1][3]:
            previous = windows[-1]
            windows[-1] = (
                previous[0],
                max(previous[1], old_end),
                previous[2],
                max(previous[3], new_end),
            )
        else:
            windows.append((old_start, old_end, new_start, new_end))

    lines_changed = 0
    previews: list[FileDiffPreviewBlock] = []
    preview_truncated = False
    old_line = 1
    new_line = 1
    old_cursor = 0
    new_cursor = 0
    for old_start, old_end, new_start, new_end in windows:
        old_line += sum(1 for _ in _LINE_BREAK.finditer(content, old_cursor, old_start))
        new_line += sum(1 for _ in _LINE_BREAK.finditer(updated, new_cursor, new_start))
        old_lines = content[old_start:old_end].splitlines(keepends=True)
        new_lines = updated[new_start:new_end].splitlines(keepends=True)
        common_line_prefix = 0
        while (
            common_line_prefix < len(old_lines)
            and common_line_prefix < len(new_lines)
            and old_lines[common_line_prefix] == new_lines[common_line_prefix]
        ):
            common_line_prefix += 1
        common_line_suffix = 0
        while (
            common_line_suffix < len(old_lines) - common_line_prefix
            and common_line_suffix < len(new_lines) - common_line_prefix
            and old_lines[-common_line_suffix - 1] == new_lines[-common_line_suffix - 1]
        ):
            common_line_suffix += 1
        old_stop = len(old_lines) - common_line_suffix
        new_stop = len(new_lines) - common_line_suffix
        changed_old_lines = old_lines[common_line_prefix:old_stop]
        changed_new_lines = new_lines[common_line_prefix:new_stop]
        lines_changed += max(len(changed_old_lines), len(changed_new_lines))
        if preview_truncated:
            old_line += sum(1 for _ in _LINE_BREAK.finditer(content, old_start, old_end))
            new_line += sum(1 for _ in _LINE_BREAK.finditer(updated, new_start, new_end))
            old_cursor = old_end
            new_cursor = new_end
            continue

        next_line_count = len(changed_old_lines) + len(changed_new_lines)
        preview: FileDiffPreviewBlock = {
            "old_start_line": (
                old_line + common_line_prefix
                if changed_old_lines
                else max(1, old_line + common_line_prefix - 1)
            ),
            "new_start_line": (
                new_line + common_line_prefix
                if changed_new_lines
                else max(1, new_line + common_line_prefix - 1)
            ),
            "old_lines": changed_old_lines,
            "new_lines": changed_new_lines,
        }
        next_byte_count = _preview_block_bytes(preview)
        if has_existing_previews or previews:
            next_byte_count += 1
        if (
            len(previews) >= remaining_blocks
            or next_line_count > remaining_lines
            or next_byte_count > remaining_bytes
        ):
            preview_truncated = True
            old_line += sum(1 for _ in _LINE_BREAK.finditer(content, old_start, old_end))
            new_line += sum(1 for _ in _LINE_BREAK.finditer(updated, new_start, new_end))
            old_cursor = old_end
            new_cursor = new_end
            continue

        previews.append(preview)
        remaining_lines -= next_line_count
        remaining_bytes -= next_byte_count
        old_line += sum(1 for _ in _LINE_BREAK.finditer(content, old_start, old_end))
        new_line += sum(1 for _ in _LINE_BREAK.finditer(updated, new_start, new_end))
        old_cursor = old_end
        new_cursor = new_end
    return updated, lines_changed, previews, preview_truncated


def _change_spans(
    content: str,
    old_str: str,
    count: int,
    change_start: int,
    change_end: int,
    length_delta: int,
) -> Iterator[tuple[int, int]]:
    search_start = 0
    accumulated_delta = 0
    for _ in range(count):
        match_start = content.find(old_str, search_start)
        mapped_start = match_start + accumulated_delta
        yield mapped_start + change_start, mapped_start + change_end
        search_start = match_start + len(old_str)
        accumulated_delta += length_delta


def _line_windows(
    content: str,
    spans: Iterator[tuple[int, int]],
) -> Iterator[tuple[int, int]]:
    breaks = iter(_LINE_BREAK.finditer(content))
    previous_line_start = 0
    line_start = 0
    next_break = next(breaks, None)
    line_end = next_break.end() if next_break is not None else len(content)
    for span_start, span_end in spans:
        while line_end <= span_start and line_end < len(content):
            previous_line_start = line_start
            line_start = line_end
            next_break = next(breaks, None)
            line_end = next_break.end() if next_break is not None else len(content)
        if (
            span_start == span_end == len(content)
            and next_break is not None
            and next_break.end() == len(content)
            and (not content or content[-1] != "\r")
        ):
            yield len(content), len(content)
            continue
        window_start = (
            previous_line_start
            if span_start > 0
            and content[span_start - 1] == "\r"
            and content[span_start : span_start + 1] != "\n"
            else line_start
        )
        while line_end <= span_end and line_end < len(content):
            previous_line_start = line_start
            line_start = line_end
            next_break = next(breaks, None)
            line_end = next_break.end() if next_break is not None else len(content)
        yield window_start, line_end


def _preview_block_bytes(block: FileDiffPreviewBlock) -> int:
    return len(json.dumps(block, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def _preview_blocks_bytes(blocks: list[FileDiffPreviewBlock]) -> int:
    return len(json.dumps(blocks, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def _atomic_write_bytes(
    target: Path,
    data: bytes,
    *,
    mode: int,
    expected_status: os.stat_result,
    parent_fd: int | None,
) -> None:
    if parent_fd is not None:
        _atomic_write_bytes_at(
            target,
            data,
            mode=mode,
            expected_status=expected_status,
            parent_fd=parent_fd,
        )
        return

    temporary_path: Path | None = None
    try:
        _assert_same_file(target, expected_status=expected_status, parent_fd=None)
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=target.parent,
            prefix=TEMPORARY_FILE_PREFIX,
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        temporary_path.chmod(mode)
        _assert_same_file(target, expected_status=expected_status, parent_fd=None)
        os.replace(temporary_path, target)
        temporary_path = None
    except PermissionError as error:
        raise build_permission_denied(target) from error
    except OSError as error:
        raise RuntimeError(f"Error writing {target}: {error}") from error
    finally:
        if temporary_path is not None:
            with contextlib.suppress(OSError):
                temporary_path.unlink(missing_ok=True)


def _atomic_write_bytes_at(
    target: Path,
    data: bytes,
    *,
    mode: int,
    expected_status: os.stat_result,
    parent_fd: int,
) -> None:
    temporary_name: str | None = None
    try:
        _assert_same_file(target, expected_status=expected_status, parent_fd=parent_fd)
        for _ in range(100):
            # A fixed short name: a prefix of `target.name` could push a long
            # name past the filesystem's 255-byte limit.
            candidate = f"{TEMPORARY_FILE_PREFIX}{secrets.token_hex(8)}"
            try:
                file_descriptor = os.open(
                    candidate,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_CLOEXEC", 0),
                    0o600,
                    dir_fd=parent_fd,
                )
            except FileExistsError:
                continue
            temporary_name = candidate
            break
        else:
            raise OSError("could not allocate a temporary file")

        with os.fdopen(file_descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
            os.fchmod(handle.fileno(), mode)
        _assert_same_file(target, expected_status=expected_status, parent_fd=parent_fd)
        os.replace(
            temporary_name,
            target.name,
            src_dir_fd=parent_fd,
            dst_dir_fd=parent_fd,
        )
        temporary_name = None
    except PermissionError as error:
        raise build_permission_denied(target) from error
    except OSError as error:
        raise RuntimeError(f"Error writing {target}: {error}") from error
    finally:
        if temporary_name is not None:
            with contextlib.suppress(OSError):
                os.unlink(temporary_name, dir_fd=parent_fd)


def _assert_same_file(
    target: Path,
    *,
    expected_status: os.stat_result,
    parent_fd: int | None,
) -> None:
    try:
        current_status = (
            os.stat(target.name, dir_fd=parent_fd, follow_symlinks=False)
            if parent_fd is not None
            else target.lstat()
        )
    except FileNotFoundError as error:
        raise SandboxToolError(
            "file_changed",
            f"File changed while preparing the edit: {target}",
            details={"path": str(target)},
        ) from error
    identity = (
        current_status.st_dev,
        current_status.st_ino,
        current_status.st_size,
        current_status.st_mtime_ns,
        stat.S_IMODE(current_status.st_mode),
    )
    expected_identity = (
        expected_status.st_dev,
        expected_status.st_ino,
        expected_status.st_size,
        expected_status.st_mtime_ns,
        stat.S_IMODE(expected_status.st_mode),
    )
    if not stat.S_ISREG(current_status.st_mode) or identity != expected_identity:
        raise SandboxToolError(
            "file_changed",
            f"File changed while preparing the edit: {target}",
            details={"path": str(target)},
        )


def _read_bounded(handle: BinaryIO, limit: int) -> tuple[str, bool]:
    handle.seek(0)
    value = handle.read(limit + 1)
    if not isinstance(value, bytes):
        raise TypeError("process output must be bytes")
    return value[:limit].decode("utf-8", errors="replace"), len(value) > limit


def _required_str(request: Mapping[str, object], name: str) -> str:
    value = request.get(name)
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    return value


def _required_nonempty_str(request: Mapping[str, object], name: str) -> str:
    value = _required_str(request, name).strip()
    if not value:
        raise ValueError(f"{name} cannot be empty")
    return value


def _optional_bool(request: Mapping[str, object], name: str, *, default: bool) -> bool:
    value = request.get(name, default)
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be a boolean")
    return value
