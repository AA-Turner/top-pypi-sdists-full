"""Agent Skills specification checks for one ``SKILL.md`` (agentskills.io).

``skill_violations`` returns one string per broken rule, each starting with the rule's
name and carrying the offending value; an empty list means the file conforms.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
NAME_MAX_CHARS = 64
DESCRIPTION_MAX_CHARS = 1024
COMPATIBILITY_MAX_CHARS = 500
BODY_MAX_LINES = 500
ALLOWED_KEYS = ("name", "description", "license", "compatibility", "metadata", "allowed-tools")

_DELIMITER = "---"


def _split_frontmatter(text: str) -> tuple[str, str] | None:
    """Return ``(frontmatter, body)`` when ``text`` opens with a ``---`` block."""
    lines = text.split("\n")
    if not lines or lines[0].rstrip() != _DELIMITER:
        return None
    for index in range(1, len(lines)):
        if lines[index].rstrip() == _DELIMITER:
            return "\n".join(lines[1:index]), "\n".join(lines[index + 1 :])
    return None


def _type_name(value: Any) -> str:
    return type(value).__name__


def _check_name(frontmatter: dict[Any, Any], directory: str) -> list[str]:
    if "name" not in frontmatter:
        return ["name missing: frontmatter has no 'name' key"]
    name = frontmatter["name"]
    if not isinstance(name, str):
        return [f"name not a string: {name!r} ({_type_name(name)})"]
    violations = []
    if not NAME_PATTERN.match(name):
        violations.append(f"name pattern: {name!r} does not match {NAME_PATTERN.pattern}")
    if len(name) > NAME_MAX_CHARS:
        violations.append(
            f"name length: {name!r} is {len(name)} characters, more than {NAME_MAX_CHARS}"
        )
    if name != directory:
        violations.append(f"name directory: {name!r} does not equal directory name {directory!r}")
    return violations


def _check_description(frontmatter: dict[Any, Any]) -> list[str]:
    if "description" not in frontmatter:
        return ["description missing: frontmatter has no 'description' key"]
    description = frontmatter["description"]
    if not isinstance(description, str):
        return [f"description not a string: {description!r} ({_type_name(description)})"]
    if not description:
        return ["description length: '' is empty, needs 1 to 1024 characters"]
    if len(description) > DESCRIPTION_MAX_CHARS:
        return [
            f"description length: {description[:40]!r}... is {len(description)} characters, "
            f"more than {DESCRIPTION_MAX_CHARS}"
        ]
    return []


def _check_keys(frontmatter: dict[Any, Any]) -> list[str]:
    allowed = ", ".join(ALLOWED_KEYS)
    return [
        f"frontmatter key: {key!r} is not one of {allowed}"
        for key in frontmatter
        if key not in ALLOWED_KEYS
    ]


def _check_metadata(frontmatter: dict[Any, Any]) -> list[str]:
    if "metadata" not in frontmatter:
        return []
    metadata = frontmatter["metadata"]
    if not isinstance(metadata, dict):
        return [f"metadata not a mapping: {metadata!r} ({_type_name(metadata)})"]
    violations = []
    for key, value in metadata.items():
        if not isinstance(key, str):
            violations.append(f"metadata key: {key!r} ({_type_name(key)}) is not a string")
        if not isinstance(value, str):
            violations.append(
                f"metadata value: {key!r} has {value!r} ({_type_name(value)}), not a string"
            )
    return violations


def _check_compatibility(frontmatter: dict[Any, Any]) -> list[str]:
    if "compatibility" not in frontmatter:
        return []
    compatibility = frontmatter["compatibility"]
    if not isinstance(compatibility, str):
        return [f"compatibility not a string: {compatibility!r} ({_type_name(compatibility)})"]
    if len(compatibility) > COMPATIBILITY_MAX_CHARS:
        return [
            f"compatibility length: {compatibility[:40]!r}... is {len(compatibility)} "
            f"characters, more than {COMPATIBILITY_MAX_CHARS}"
        ]
    return []


def _check_body(body: str) -> list[str]:
    line_count = len(body.splitlines())
    if line_count > BODY_MAX_LINES:
        return [f"body length: {line_count} lines, more than {BODY_MAX_LINES}"]
    return []


def skill_violations(path: str | Path) -> list[str]:
    """Return the Agent Skills specification violations of the ``SKILL.md`` at ``path``."""
    skill_path = Path(path)
    text = skill_path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    split = _split_frontmatter(text)
    if split is None:
        first_line = text.split("\n", 1)[0]
        return [f"frontmatter missing: file opens with {first_line[:60]!r}, not a '---' block"]
    raw_frontmatter, body = split
    try:
        frontmatter = yaml.safe_load(raw_frontmatter)
    except yaml.YAMLError as exc:
        return [f"frontmatter not YAML: {str(exc).splitlines()[0]}"]
    if not isinstance(frontmatter, dict):
        return [f"frontmatter not a mapping: {frontmatter!r} ({_type_name(frontmatter)})"]
    return [
        *_check_name(frontmatter, skill_path.parent.name),
        *_check_description(frontmatter),
        *_check_keys(frontmatter),
        *_check_metadata(frontmatter),
        *_check_compatibility(frontmatter),
        *_check_body(body),
    ]
