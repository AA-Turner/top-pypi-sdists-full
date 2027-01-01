"""Deterministic fixes for the Dockerfiles in cloud submissions."""

import base64
import binascii
import re
from pathlib import Path


_PIP_INSTALL = re.compile(
    r"[ \t]*(?i:RUN)[ \t]+(?:pip3?|python(?:3(?:\.\d+)?)?[ \t]+-m[ \t]+pip)"
    r"[ \t]+install(?=[ \t\\\r\n])",
)
_SEPARATOR = re.compile(r"((?:[ \t]+|\\\r?\n)+)")
_VERSION = r"[0-9][A-Za-z0-9.*!+_-]*"
_SPECIFIER = rf"(?:===|==|!=|~=|>=|<=|>|<){_VERSION}"
_REQUIREMENT = re.compile(
    rf"[A-Za-z0-9][A-Za-z0-9_.-]*(?:\[[A-Za-z0-9_,.-]+\])?"
    rf"{_SPECIFIER}(?:,{_SPECIFIER})*"
)
_PLAIN = re.compile(r"[A-Za-z0-9_./@:+,\[\]=%!~*-]+")
_FLAGS = {
    "--no-cache-dir", "--disable-pip-version-check", "--no-deps", "--upgrade",
    "-U", "--force-reinstall", "--no-build-isolation", "--pre", "--user", "-q", "-v",
}
_SIMPLE_RUN = re.compile(r"[ \t]*(?i:RUN)[ \t]+[A-Za-z0-9_./@%+=:, \t-]+")
_AND = re.compile(r"^[ \t]*&&[ \t]+\S")
_MAX_LINE_BYTES = 65535
_BASE64_CHUNK_SIZE = 8192
_INLINE_BASE64 = re.compile(
    r"""(?P<indent>[ \t]*)(?P<command>(?i:RUN)[ \t]+printf[ \t]+(?:'%s'|"%s"))"""
    r"""[ \t]+(?P<quote>['"])(?P<data>[A-Za-z0-9+/]+={0,2})(?P=quote)"""
    r"""(?P<pipe>[ \t]+\|[ \t]+base64[ \t]+(?:-d|--decode)[ \t]+>[ \t]*[A-Za-z0-9_./-]+[ \t]*)"""
)
_BASE64_PLACEHOLDER = re.compile(
    r"""(?P<quote>['"])(?P<name><[A-Z0-9_]*BASE64[A-Z0-9_]*>)(?P=quote)"""
    r"[ \t]*(?:\\\r?\n[ \t]*)?\|[ \t]*(?:\\\r?\n[ \t]*)?"
    r"base64[ \t]+(?:-d|--decode)(?=[ \t\r\n<>;&|]|$)"
)


class RefineRejected(ValueError):
    """The task must be corrected before it can be uploaded."""


def _quote_requirements(instruction: str) -> str:
    command = _PIP_INSTALL.match(instruction)
    if command is None:
        return instruction
    body = instruction.rstrip("\r\n")
    parts = _SEPARATOR.split(body[command.end():])
    for index in range(0, len(parts), 2):
        word = parts[index]
        if not word or word in _FLAGS:
            continue
        if word[0] in "'\"" and word[-1] == word[0] and _REQUIREMENT.fullmatch(word[1:-1]):
            continue
        if _REQUIREMENT.fullmatch(word) and any(mark in word for mark in "<>"):
            parts[index] = f"'{word}'"
        elif word.startswith("-") or not _PLAIN.fullmatch(word):
            # Unrecognized options or shell syntax can change how arguments are interpreted.
            return instruction
    return instruction[:command.end()] + "".join(parts) + instruction[len(body):]


def _split_inline_base64(line: str) -> str | None:
    body = line.rstrip("\r\n")
    match = _INLINE_BASE64.fullmatch(body)
    if not match:
        return None
    encoded = match["data"]
    try:
        base64.b64decode(encoded, validate=True)
    except binascii.Error:
        return None
    ending = line[len(body):]
    continuation = " \\" + (ending or "\n") + match["indent"] + "    "
    chunks = [
        f"'{encoded[start:start + _BASE64_CHUNK_SIZE]}'"
        for start in range(0, len(encoded), _BASE64_CHUNK_SIZE)
    ]
    rewritten = match["indent"] + continuation.join([match["command"], *chunks]) + match["pipe"] + ending
    if any(len(part) > _MAX_LINE_BYTES for part in rewritten.splitlines()):
        return None
    return rewritten


def _refine_dockerfile(source: str) -> tuple[str, list[tuple[int, str]], list[tuple[int, str]]]:
    lines = source.splitlines(keepends=True)
    notices = []
    errors = []
    # Alternate shells, escape directives and heredocs require Dockerfile-aware parsing.
    simple_shell = not re.search(r"^[ \t]*(?:#[ \t]*escape\s*=|SHELL\b)|<<", source, re.MULTILINE | re.IGNORECASE)
    replacements = {}
    previous_instruction_line = ""
    for index, line in enumerate(lines, start=1):
        body = line.rstrip("\r\n")
        size = len(body.encode("utf-8", errors="surrogateescape"))
        if size > _MAX_LINE_BYTES:
            if simple_shell and not previous_instruction_line.endswith("\\") and (rewritten := _split_inline_base64(line)):
                replacements[index] = rewritten
            else:
                errors.append((index, f"line is {size:,} bytes (BuildKit limit {_MAX_LINE_BYTES:,}). Split the line."))
        if content := body.strip():
            if not content.startswith("#"):
                previous_instruction_line = content
    for match in _BASE64_PLACEHOLDER.finditer(source):
        line_number = source.count("\n", 0, match.start("name")) + 1
        # Walk back over physical continuation lines to find the instruction.
        start = line_number - 1
        while start and lines[start - 1].rstrip().endswith("\\"):
            start -= 1
        if re.match(r"^[ \t]*(?i:RUN)[ \t]+", lines[start]) and not lines[line_number - 1].lstrip().startswith("#"):
            errors.append((line_number, f"unfilled Base64 placeholder {match['name']}. Replace it with the encoded content."))
    if errors:
        return source, notices, sorted(errors)
    if not simple_shell:
        return source, notices, errors
    output = []
    pending = ""
    start = 1
    for number, line in enumerate(lines, start=1):
        if number in replacements:
            output.append(replacements[number])
            notices.append((number, "split oversized inline Base64 across RUN continuation lines in upload."))
            start = number + 1
            continue
        body = line.rstrip("\r\n")
        end = line[len(body):]
        body = body.rstrip(" \t")
        trailing = len(body) - len(body.rstrip("\\"))
        # BuildKit treats an immediately preceding backslash as escaping the continuation.
        if (not pending and number < len(lines) and _AND.match(lines[number])
                and trailing in (0, 2) and _SIMPLE_RUN.fullmatch(body.rstrip("\\"))):
            line = body.rstrip("\\").rstrip(" \t") + " \\" + end
            notices.append((number, "repaired RUN continuation before && in upload."))
            trailing = 1
        if not pending and _AND.match(line):
            notices.append((number, "standalone &&; check the preceding RUN continuation."))
        pending += line
        if trailing == 1 or trailing == 3:
            continue
        refined = _quote_requirements(pending)
        if refined != pending:
            notices.append((start, "quoted pip version requirements in upload."))
        output.append(refined)
        pending = ""
        start = number + 1
    return "".join(output) + pending, sorted(notices), errors


def plan_refinement(task: Path) -> tuple[dict[Path, str], list[str]]:
    changes = {}
    messages = []
    rejected = []
    for directory in ("environment", "tests"):
        relative = Path(directory) / "Dockerfile"
        path = task / relative
        if path.parent.is_symlink() or path.is_symlink() or not path.is_file():
            continue
        source = path.read_bytes().decode("utf-8", errors="surrogateescape")
        refined, notices, errors = _refine_dockerfile(source)
        if refined != source:
            changes[relative] = refined
        messages.extend(f"{relative}:{line}: {message}" for line, message in notices)
        rejected.extend(f"{relative}:{line}: {message}" for line, message in errors)
    if rejected:
        raise RefineRejected("\n".join([*rejected, "This task submission was not stored. Fix the listed issues and resubmit."]))
    return changes, messages
