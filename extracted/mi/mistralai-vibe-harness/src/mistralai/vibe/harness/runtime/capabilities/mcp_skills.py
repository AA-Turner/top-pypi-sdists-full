"""The SEP-2640 rules a host applies to the skills of an MCP server.

``skills/list`` gives each skill's URI, its frontmatter and a manifest of its files, each with its
size and SHA-256 digest. A host that writes a skill into a sandbox needs a skill path that is a safe
folder path, a manifest it can check each file against, and a ``SKILL.md`` that matches its listing
before the model sees it.

These rules read a listing and check a served ``SKILL.md``. Which listed skills a host serves, for
example only those whose ``SKILL.md`` is their only file, is the host's choice.
"""

import base64
import hashlib
import math
import posixpath
import re
from collections.abc import Hashable, Iterator
from typing import Annotated, Any, Literal

import pydantic_core
import yaml
from pydantic import AfterValidator, ConfigDict, Field, JsonValue

from ..model import RuntimeModel
from .skills import (
    MAX_SKILL_DESCRIPTION_LENGTH,
    MAX_SKILL_MARKDOWN_BYTES,
    Sha256Hex,
    SkillFolder,
    SkillSourceFile,
    is_safe_path_segment,
    local_skill_folder,
    skill_md_frontmatter_source,
)

SKILL_ENTRY_FILE = "SKILL.md"
SKILL_URI_PREFIX = "skill://"

# A skill path names the skill's folder in a sandbox.
_MAX_SKILL_PATH_LENGTH = 255
_MAX_SKILL_PATH_SEGMENTS = 8
# The Agent Skills name rule: lowercase letters and digits in parts joined by "-", at most 64
# characters.
_SKILL_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_MAX_SKILL_NAME_LENGTH = 64
# Safety guards on what a server makes a host parse and keep. PyYAML reads in pure Python, about a
# second of CPU per 150 KB of flow items, and every reading parses the frontmatter again.
_MAX_FRONTMATTER_SOURCE_BYTES = 32 * 1024
_MAX_FRONTMATTER_DEPTH = 32
# JSON renders a YAML frontmatter in at most 8 bytes per YAML byte: `{a, b}` lists as
# `{"a":null,"b":null}`.
_JSON_BYTES_PER_YAML_BYTE = 8
_SHA256_PREFIX = "sha256:"
_SHA256_HEX = re.compile(r"[0-9a-f]{64}")

type McpSkillMismatch = Literal["digest_mismatch", "frontmatter_mismatch"]
"""How a served ``SKILL.md`` differs from its listing: other bytes, or another frontmatter."""


def _safe_path(path: str) -> str:
    if not all(is_safe_path_segment(segment) for segment in path.split("/")):
        raise ValueError("the path is not a safe folder path")
    return path


class ListedMcpSkill(RuntimeModel):
    """One listed skill a host can serve, and what its ``SKILL.md`` must be.

    Saved and restored as it is: its fields check their shape only, and ``listed_mcp_skill`` applies
    the limits, so a later limit does not refuse a saved one.
    """

    model_config = ConfigDict(frozen=True)

    skill_path: Annotated[str, AfterValidator(_safe_path)]
    """The skill's path in its URI, ``skill://<skill_path>/SKILL.md``; its last segment is the skill
    name."""
    description: Annotated[str, Field(min_length=1)]
    """The frontmatter description, stripped as a catalog shows it."""
    digest: Sha256Hex
    """SHA-256 digest of ``SKILL.md``, as the listing's manifest gives it."""
    size: Annotated[int, Field(ge=0)]
    """Size of ``SKILL.md`` in bytes, as the listing's manifest gives it."""
    frontmatter: dict[str, JsonValue]
    """The listed frontmatter, which the served ``SKILL.md``'s must equal field by field."""
    has_support_files: bool
    """Whether the manifest lists files other than ``SKILL.md``, such as references or scripts."""

    @property
    def name(self) -> str:
        return posixpath.basename(self.skill_path)

    @property
    def uri(self) -> str:
        return f"{SKILL_URI_PREFIX}{self.skill_path}/{SKILL_ENTRY_FILE}"


class McpSkillMismatchError(ValueError):
    """A served ``SKILL.md`` that is not the one its listing described."""

    def __init__(self, message: str, reason: McpSkillMismatch) -> None:
        super().__init__(message)
        self.reason: McpSkillMismatch = reason


def listed_mcp_skill(entry: JsonValue) -> ListedMcpSkill:
    """Read one ``skills/list`` entry, or raise ``ValueError`` saying why a host cannot serve it.

    It cannot serve a skill whose files cannot be checked (``"dynamic"`` resources, no ``SKILL.md``
    in the manifest, a file outside the skill's folder, a malformed digest), one whose path or name
    the sandbox cannot hold, or one whose listed frontmatter no ``SKILL.md`` it reads can hold.
    """

    if not isinstance(entry, dict):
        raise ValueError("the entry is not an object")
    uri, frontmatter, resources = entry.get("uri"), entry.get("frontmatter"), entry.get("resources")
    if not isinstance(uri, str) or not uri.startswith(SKILL_URI_PREFIX):
        raise ValueError("the entry has no skill:// URI")
    skill_path = uri.removeprefix(SKILL_URI_PREFIX).removesuffix(f"/{SKILL_ENTRY_FILE}")
    if skill_path == uri.removeprefix(SKILL_URI_PREFIX):
        raise ValueError("the skill URI does not name a SKILL.md")
    _check_skill_path(skill_path)
    name = posixpath.basename(skill_path)
    if len(name) > _MAX_SKILL_NAME_LENGTH or not _SKILL_NAME.fullmatch(name):
        raise ValueError("the skill path does not end in a skill name")
    if not isinstance(frontmatter, dict):
        raise ValueError("the entry has no frontmatter")
    if frontmatter.get("name") != name:
        raise ValueError("the frontmatter name does not match the skill URI")
    description = frontmatter.get("description")
    if not isinstance(description, str) or not description.strip():
        raise ValueError("the frontmatter has no description")
    if len(description) > MAX_SKILL_DESCRIPTION_LENGTH:
        raise ValueError(f"the description is over {MAX_SKILL_DESCRIPTION_LENGTH} characters")
    if not isinstance(resources, list):
        raise ValueError(
            "the skill's files are dynamic, so they cannot be checked against a manifest"
        )
    files = [_manifest_file(resource, skill_path) for resource in resources]
    # A case-insensitive file system holds SKILL.md and skill.md as one file.
    if len({path.casefold() for path, _digest, _size in files}) < len(files):
        raise ValueError("the manifest lists a file twice")
    skill_md = next((file for file in files if file[0] == SKILL_ENTRY_FILE), None)
    if skill_md is None:
        raise ValueError(f"the manifest lists no {SKILL_ENTRY_FILE}")
    _path, digest, size = skill_md
    if size > MAX_SKILL_MARKDOWN_BYTES:
        raise ValueError(f"its {SKILL_ENTRY_FILE} is over {MAX_SKILL_MARKDOWN_BYTES} bytes")
    _check_listed_frontmatter(frontmatter, size)
    return ListedMcpSkill(
        skill_path=skill_path,
        description=description.strip(),
        digest=digest,
        size=size,
        frontmatter=frontmatter,
        has_support_files=len(files) > 1,
    )


def checked_skill_md(content: bytes, listed: ListedMcpSkill) -> SkillFolder:
    """The ``SKILL.md`` a server served for ``listed``, checked against the listing.

    Raises ``McpSkillMismatchError`` when its size or its SHA-256 digest differs from the listing
    (``digest_mismatch``), or when it is not a valid skill or a field of its frontmatter differs
    from the listed frontmatter (``frontmatter_mismatch``).
    """

    # SEP-2640: a read of another length is a verification failure equivalent to a digest mismatch.
    if len(content) != listed.size:
        raise McpSkillMismatchError(
            f"{SKILL_ENTRY_FILE} is {len(content)} bytes, not the {listed.size} the server listed",
            "digest_mismatch",
        )
    if hashlib.sha256(content).hexdigest() != listed.digest:
        raise McpSkillMismatchError(
            f"{SKILL_ENTRY_FILE} does not match the digest the server listed, so the server changed"
            " the skill since it listed it",
            "digest_mismatch",
        )
    # A server that reads its files as UTF-8 with a BOM lists one that starts with it.
    markdown = content.removeprefix(b"\xef\xbb\xbf")
    # Every field, not only the name and the description: what the listing showed is what the
    # model gets. A server reads its YAML as 1.2 (the TS SDK) or 1.1 (FastMCP), with or without
    # the frontmatter's final line break: the frontmatter matches when one reading equals the
    # listing.
    first_difference: str | None = None
    problem: str | None = None
    for reading in _frontmatter_readings(markdown):
        if isinstance(reading, str):
            problem = problem or reading
            continue
        differing = _differing_field(listed.frontmatter, reading)
        if differing is None:
            break
        first_difference = first_difference or differing
    else:
        if first_difference is None:
            raise McpSkillMismatchError(
                f"it is not a valid skill: {problem}", "frontmatter_mismatch"
            )
        raise McpSkillMismatchError(
            f"the {SKILL_ENTRY_FILE} frontmatter differs from the listing in"
            f" {first_difference[:64]!r}",
            "frontmatter_mismatch",
        )
    try:
        return local_skill_folder(
            [
                SkillSourceFile(
                    path=SKILL_ENTRY_FILE, content_base64=base64.b64encode(markdown).decode()
                )
            ]
        )
    # A hostile YAML file can make PyYAML raise more than ValueError, such as a KeyError.
    except Exception as error:  # noqa: BLE001
        raise McpSkillMismatchError(
            f"it is not a valid skill: {error}", "frontmatter_mismatch"
        ) from error


_JSON_TAGS = frozenset(
    f"tag:yaml.org,2002:{tag}" for tag in ("str", "int", "float", "bool", "null", "seq", "map")
)


class _FrontmatterRules(yaml.SafeLoader):
    """What every reading of a served frontmatter refuses.

    An anchor or an alias: an alias repeats a value without copying it, so a few hundred bytes can
    stand for more values than a host can compare. A value JSON cannot list, such as a date or
    binary. A key that is not text, which could hide behind the text key a listing gives. A key
    given twice, whose first value the listing never shows.
    """

    def compose_node(self, parent: yaml.Node | None, index: object) -> yaml.Node | None:
        if self.check_event(yaml.AliasEvent) or getattr(self.peek_event(), "anchor", None):
            raise ValueError("its frontmatter uses YAML anchors or aliases")
        return super().compose_node(parent, index)  # type: ignore[arg-type]

    def construct_object(self, node: yaml.Node, deep: bool = False) -> object:
        if node.tag not in _JSON_TAGS:
            raise ValueError(f"its frontmatter has a value of type {node.tag[:64]!r}")
        return super().construct_object(node, deep=deep)

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Hashable, Any]:
        mapping: dict[Hashable, Any] = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise ValueError("its frontmatter has a key that is not text")
            if key in mapping:
                raise ValueError(f"its frontmatter gives {key[:64]!r} twice")
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


class _SafeSchemaLoader(_FrontmatterRules):
    """PyYAML's YAML 1.1 safe schema, as FastMCP reads a frontmatter."""


class _CoreSchemaLoader(_FrontmatterRules):
    """PyYAML with the plain scalars of the YAML 1.2 core schema, as the YAML 1.2 parsers of
    SEP-2640 servers, such as the TS SDK's, read them: ``yes`` and ``2025-01-01`` stay text."""


def _core_int(loader: _CoreSchemaLoader, node: yaml.ScalarNode) -> int:
    text = loader.construct_scalar(node)
    if text.startswith("0o"):
        return int(text[2:], 8)
    if text.startswith("0x"):
        return int(text[2:], 16)
    return int(text)


def _core_float(loader: _CoreSchemaLoader, node: yaml.ScalarNode) -> float:
    text = loader.construct_scalar(node).lower()
    if text.endswith(".inf"):
        return -math.inf if text.startswith("-") else math.inf
    if text == ".nan":
        return math.nan
    return float(text)


def _core_bool(loader: _CoreSchemaLoader, node: yaml.ScalarNode) -> bool:
    text = loader.construct_scalar(node).lower()
    if text not in ("true", "false"):
        raise ValueError(f"its frontmatter has a boolean that is not true or false: {text[:16]!r}")
    return text == "true"


_CoreSchemaLoader.yaml_implicit_resolvers = {}
for _tag, _pattern, _first in (
    ("null", r"~|null|Null|NULL|", "~nN"),
    ("bool", r"true|True|TRUE|false|False|FALSE", "tTfF"),
    ("int", r"[-+]?[0-9]+|0o[0-7]+|0x[0-9a-fA-F]+", "-+0123456789"),
    (
        "float",
        r"[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)(?:[eE][-+]?[0-9]+)?"
        r"|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN)",
        "-+.0123456789",
    ),
):
    _CoreSchemaLoader.add_implicit_resolver(
        f"tag:yaml.org,2002:{_tag}",
        re.compile(rf"^(?:{_pattern})$"),
        [*_first, ""] if _tag == "null" else list(_first),
    )
_CoreSchemaLoader.add_constructor("tag:yaml.org,2002:int", _core_int)
_CoreSchemaLoader.add_constructor("tag:yaml.org,2002:float", _core_float)
_CoreSchemaLoader.add_constructor("tag:yaml.org,2002:bool", _core_bool)


def _frontmatter_readings(markdown: bytes) -> Iterator[dict[str, object] | str]:
    """Each reading of a served frontmatter, one at a time, or why it could not be read.

    YAML 1.2 with the final line break first, as the TS SDK reads it, then without it; then YAML 1.1
    without it, as FastMCP reads it, then with it.
    """

    try:
        source = skill_md_frontmatter_source(markdown)
    except ValueError as error:
        yield str(error)
        return
    if len(source.encode()) > _MAX_FRONTMATTER_SOURCE_BYTES:
        yield f"its frontmatter is over {_MAX_FRONTMATTER_SOURCE_BYTES} bytes"
        return
    trimmed = source.removesuffix("\n")
    for loader, text in (
        (_CoreSchemaLoader, source),
        (_CoreSchemaLoader, trimmed),
        (_SafeSchemaLoader, trimmed),
        (_SafeSchemaLoader, source),
    ):
        try:
            frontmatter = yaml.load(text, Loader=loader)  # noqa: S506 - a safe loader
        # A frontmatter nested deep enough makes the YAML parser exceed the recursion limit.
        except RecursionError:
            yield "its frontmatter is nested too deeply"
            continue
        except yaml.YAMLError as error:
            yield f"its frontmatter is not valid YAML: {error}"
            continue
        # The rules above, or a value PyYAML cannot build, such as a float tag on empty text.
        except ValueError as error:
            yield str(error)
            continue
        # A hostile YAML file can make PyYAML raise more, such as a KeyError for a bool tag.
        except Exception as error:  # noqa: BLE001
            yield f"its frontmatter is not valid YAML: {type(error).__name__}"
            continue
        if not isinstance(frontmatter, dict):
            yield "its frontmatter is not a YAML mapping"
            continue
        yield frontmatter


def _differing_field(listed: dict[str, JsonValue], served: dict[str, object]) -> str | None:
    """The first field, by name, whose served value differs from the listed one, or ``None``."""

    for key in sorted({*listed, *served}):
        if key not in listed or key not in served:
            return key
        try:
            if not _same_value(listed[key], served[key]):
                return key
        except RecursionError:
            return key
    return None


def _same_value(listed: JsonValue, served: object) -> bool:
    """Whether ``served``, as YAML read it, is the value the listing gives as JSON.

    A number is compared by its value as a double, since a YAML 1.2 server lists ``1.0`` as ``1``;
    a boolean equals only a boolean.
    """

    if isinstance(served, float) and not math.isfinite(served):
        # JSON has no infinity or NaN: a JavaScript server lists them as null.
        return listed is None or (
            isinstance(listed, float)
            and (listed == served or (math.isnan(listed) and math.isnan(served)))
        )
    if isinstance(listed, bool) or isinstance(served, bool):
        return type(listed) is type(served) and listed == served
    if isinstance(listed, int | float) and isinstance(served, int | float):
        # A JSON number is a double to a JavaScript server, so it lists a large integer rounded.
        try:
            return float(listed) == float(served)
        except OverflowError:
            return listed == served
    if isinstance(listed, list):
        return (
            isinstance(served, list)
            and len(served) == len(listed)
            and all(_same_value(item, other) for item, other in zip(listed, served, strict=True))
        )
    if isinstance(listed, dict):
        return (
            isinstance(served, dict)
            and all(isinstance(key, str) for key in served)
            and served.keys() == listed.keys()
            and all(_same_value(listed[key], served[key]) for key in listed)
        )
    if isinstance(listed, str) and isinstance(served, str):
        # PyYAML reads an escaped surrogate pair, such as "\ud83d\ude00" in a quoted value, as two
        # lone surrogates.
        return served == listed or _paired_surrogates(served) == listed
    return type(served) is type(listed) and served == listed


def _paired_surrogates(text: str) -> str:
    try:
        return text.encode("utf-16", "surrogatepass").decode("utf-16")
    except UnicodeError:
        return text


def _check_listed_frontmatter(frontmatter: dict[str, JsonValue], size: int) -> None:
    """Refuse a listed frontmatter a host could not keep, or that no ``SKILL.md`` it reads holds."""

    depth, stack = 0, list[tuple[JsonValue, int]]([(frontmatter, 1)])
    while stack:
        value, level = stack.pop()
        depth = max(depth, level)
        if depth > _MAX_FRONTMATTER_DEPTH:
            raise ValueError(f"the frontmatter is nested over {_MAX_FRONTMATTER_DEPTH} levels")
        if isinstance(value, dict):
            stack.extend((item, level + 1) for item in value.values())
        elif isinstance(value, list):
            stack.extend((item, level + 1) for item in value)
    try:
        rendered = pydantic_core.to_json(frontmatter)
    except (ValueError, pydantic_core.PydanticSerializationError) as error:
        raise ValueError("the frontmatter cannot be kept as JSON") from error
    if len(rendered) > _JSON_BYTES_PER_YAML_BYTE * min(size, _MAX_FRONTMATTER_SOURCE_BYTES):
        raise ValueError(f"the frontmatter is larger than its {SKILL_ENTRY_FILE} can hold")


def _check_skill_path(path: str) -> None:
    if (
        len(path) > _MAX_SKILL_PATH_LENGTH
        or len(path.split("/")) > _MAX_SKILL_PATH_SEGMENTS
        or not all(is_safe_path_segment(segment) for segment in path.split("/"))
    ):
        raise ValueError("the path is not a safe folder path")


def _manifest_file(resource: JsonValue, skill_path: str) -> tuple[str, str, int]:
    """One manifest entry: its path under the skill's folder, its SHA-256 digest and its size."""

    if not isinstance(resource, dict):
        raise ValueError("a manifest entry is not an object")
    uri, digest, size = resource.get("uri"), resource.get("digest"), resource.get("size")
    folder = f"{SKILL_URI_PREFIX}{skill_path}/"
    # Only SKILL.md is written: another file's path is checked when a host serves that file.
    if not isinstance(uri, str) or not uri.startswith(folder) or uri == folder:
        raise ValueError("a manifest entry is not a file under the skill's folder")
    path = uri.removeprefix(folder)
    if not isinstance(size, int) or isinstance(size, bool) or size < 0:
        raise ValueError("a manifest entry has no size")
    if not isinstance(digest, str) or not _SHA256_HEX.fullmatch(
        digest.removeprefix(_SHA256_PREFIX)
    ):
        raise ValueError("a manifest entry has no SHA-256 digest")
    return path, digest.removeprefix(_SHA256_PREFIX), size


__all__ = [
    "SKILL_ENTRY_FILE",
    "SKILL_URI_PREFIX",
    "ListedMcpSkill",
    "McpSkillMismatch",
    "McpSkillMismatchError",
    "checked_skill_md",
    "listed_mcp_skill",
]
