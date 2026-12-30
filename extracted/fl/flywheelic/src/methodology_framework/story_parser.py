"""Story frontmatter parsing, body rendering, estimate parsing, and URL helpers.

Extracted from sync_stories_to_jira.py to provide focused, reusable
story parsing primitives independent of the Jira sync engine.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Sequence
from pathlib import Path, PurePosixPath, PureWindowsPath

import frontmatter
import yaml
from frontmatter.default_handlers import YAMLHandler

from methodology_framework.ci_annotations import emit_annotation
from methodology_framework.story_model import (
    DONE_TIER,
    EPIC_CLOSED,
    EPIC_OPEN,
    EPIC_STATUSES,
    EpicMeta,
    RegressionTest,
    StoryMeta,
    is_in_done_tier,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Frontmatter parsing
# ---------------------------------------------------------------------------


# Shape of a ``dedupe_allow`` entry: a bare Jira key (METH-114).
_DEDUPE_ALLOW_KEY_RE = re.compile(r"^[A-Z][A-Z0-9]*-[0-9]+$")


class DuplicateFrontmatterKeyError(ValueError):
    """Frontmatter declares the same top-level key more than once."""

    def __init__(self, keys: Sequence[str]) -> None:
        self.keys = list(keys)
        super().__init__(
            f"Duplicated top-level frontmatter key(s) {', '.join(self.keys)}: YAML would "
            "resolve them last-wins, so the file is unparseable rather than silently read."
        )


class _DuplicateKeyRejectingLoader(yaml.SafeLoader):
    """SafeLoader that refuses a document whose root mapping repeats a key.

    YAML resolves a duplicated key last-wins, so a hand-unioned merge conflict
    that keeps both sides of ``jira_key`` reads as whichever side landed second
    — silently nulling a live key. The collapse happens during construction, so
    the repeat is only visible on the still-unconstructed node.
    """

    def construct_document(self, node: yaml.Node) -> object:
        if isinstance(node, yaml.MappingNode):
            seen: set[str] = set()
            duplicates: list[str] = []
            for key_node, _value_node in node.value:
                if not isinstance(key_node, yaml.ScalarNode):
                    continue
                key = key_node.value
                if key in seen and key not in duplicates:
                    duplicates.append(key)
                seen.add(key)
            if duplicates:
                raise DuplicateFrontmatterKeyError(duplicates)
        return super().construct_document(node)


class _StrictYAMLHandler(YAMLHandler):
    """The shipped YAML frontmatter handler, loading through the strict loader."""

    def load(self, fm: str, **kwargs: object) -> dict[str, object]:
        loaded = yaml.load(fm, Loader=_DuplicateKeyRejectingLoader)
        return loaded if isinstance(loaded, dict) else {}


_STRICT_YAML_HANDLER = _StrictYAMLHandler()


def parse_story_frontmatter(content: str) -> dict[str, object]:
    """Parse story frontmatter without requiring the fields of a complete story."""
    meta, _ = frontmatter.parse(content, handler=_STRICT_YAML_HANDLER)
    return meta


def parse_story_file(path: Path) -> StoryMeta:
    """Parse a story .md file and return structured metadata."""
    post = frontmatter.load(str(path), handler=_STRICT_YAML_HANDLER)
    meta = post.metadata

    slug = path.stem
    is_canceled = slug.startswith("_")
    if is_canceled:
        slug = slug.lstrip("_")

    title_raw = meta.get("title", "")
    if not title_raw:
        raise ValueError(f"Missing required 'title' in frontmatter: {path}")
    title = str(title_raw)

    story_type = str(meta.get("type", "task"))

    labels_raw = meta.get("labels", [])
    labels: list[str] = (
        [str(x) for x in labels_raw] if isinstance(labels_raw, list) else [str(labels_raw)]
    )

    requirements_raw = meta.get("requirements", [])
    requirements: list[str] = (
        [str(x) for x in requirements_raw]
        if isinstance(requirements_raw, list)
        else [str(requirements_raw)]
    )

    depends_on_raw = meta.get("depends_on", [])
    depends_on: list[str] = (
        [str(x) for x in depends_on_raw]
        if isinstance(depends_on_raw, list)
        else [str(depends_on_raw)]
    )

    parent_raw = meta.get("parent")
    parent: str | None = None
    if parent_raw is not None:
        parent_str = str(parent_raw)
        if parent_str.lower() != "null" and parent_str != "":
            parent = parent_str

    tasks_raw = meta.get("tasks", [])
    tasks: list[str] = (
        [str(x) for x in tasks_raw] if isinstance(tasks_raw, list) else [str(tasks_raw)]
    )

    estimate = str(meta.get("estimate", "0h"))
    jira_key_raw = meta.get("jira_key")
    jira_key: str | None = None
    if jira_key_raw is not None and str(jira_key_raw).lower() != "null":
        jira_key = str(jira_key_raw)

    waived = bool(meta.get("waived", False))

    acu_budget = parse_acu_budget(meta.get("acu_budget"))

    dedupe_allow = _parse_dedupe_allow(slug, meta.get("dedupe_allow", []))

    body = render_body(post.content)

    return StoryMeta(
        slug=slug,
        path=path,
        title=title,
        story_type=story_type,
        labels=labels,
        requirements=requirements,
        depends_on=depends_on,
        parent=parent,
        tasks=tasks,
        estimate=estimate,
        jira_key=jira_key,
        body=body,
        is_canceled=is_canceled,
        waived=waived,
        acu_budget=acu_budget,
        dedupe_allow=dedupe_allow,
        regression_test=_parse_regression_test(path, meta.get("regression_test")),
        has_authoring_stage="authoring_stage" in meta,
        authoring_stage=meta.get("authoring_stage"),
    )


def _parse_regression_test(story_path: Path, raw: object) -> RegressionTest | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ValueError(f"regression_test must be a mapping: {story_path}")
    kind, path, name = raw.get("kind"), raw.get("path"), raw.get("name")
    if not isinstance(kind, str) or kind not in ("unit", "scenario"):
        raise ValueError(f"regression_test.kind must be unit or scenario: {story_path}")
    if (
        not isinstance(path, str)
        or not path.strip()
        or "\0" in path
        or PurePosixPath(path).is_absolute()
        or PureWindowsPath(path).anchor
        or ".." in PureWindowsPath(path).parts
    ):
        raise ValueError(f"regression_test.path must be a repo-relative file path: {story_path}")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"regression_test.name must be a nonempty string: {story_path}")
    return RegressionTest(kind, path, name.strip())


def _parse_dedupe_allow(slug: str, raw: object) -> list[str]:
    """Parse ``dedupe_allow`` frontmatter into a list of Jira keys.

    A scalar is accepted as a one-element list, matching how every other list
    field here degrades. Entries that are not Jira-key-shaped are reported at
    ``::warning::`` grade and kept: an exemption that cannot match is an
    authoring mistake worth naming, and dropping it silently would hide it
    (§ 3.13 loud-on-partial).
    """
    if raw is None:
        return []
    entries = [str(x).strip() for x in raw] if isinstance(raw, list) else [str(raw).strip()]
    keys = [entry for entry in entries if entry]
    malformed = [key for key in keys if not _DEDUPE_ALLOW_KEY_RE.match(key)]
    if malformed:
        emit_annotation(
            f"::warning::Story '{slug}' declares dedupe_allow entry(ies) that are not "
            f"Jira keys: {', '.join(malformed)}. Expected the <PROJECT>-<NUMBER> form "
            "(e.g. METH-114)."
        )
    return keys


def epic_status_from_position(path: Path, stories_root: Path | None = None) -> str:
    """Derive an epic's state from where its marker sits in the story library.

    An epic is closed iff its marker is under the ``done/`` tier. When
    *stories_root* is unknown the derivation falls back to any ``done``
    segment in the marker's path, which is the same judgment for every
    library laid out per the spec.
    """
    if stories_root is not None:
        in_done = is_in_done_tier(path, stories_root)
    else:
        in_done = DONE_TIER in path.parts
    return EPIC_CLOSED if in_done else EPIC_OPEN


def parse_epic_file(path: Path, stories_root: Path | None = None) -> EpicMeta:
    """Parse an ``epic.md`` marker file and return structured metadata.

    Frontmatter shape: ``{title: str, jira_key: str | null, feature_branch: bool}``.
    The epic's slug is its containing directory name.

    ``feature_branch`` is optional and defaults to ``False``; when true, every
    story under the epic opens its implementation PR against ``fb/<slug>`` (see
    :attr:`~methodology_framework.story_model.EpicMeta.target_branch`). A
    non-boolean value is a hard parse error naming the file: a flag that decides
    where implementation lands must never be read from an ambiguous value.

    Closure is **not** read from frontmatter: it is declared in Jira and recorded
    in git by position, so ``status`` is derived from the marker's tier (see
    :func:`epic_status_from_position`). A leftover ``status:`` key is ignored and
    logged as deprecated — louder when it contradicts position, since that marker
    is actively misleading a reader.
    """
    post = frontmatter.load(str(path))
    meta = post.metadata

    slug = path.parent.name

    title_raw = meta.get("title", "")
    if not title_raw:
        raise ValueError(f"Missing required 'title' in epic frontmatter: {path}")
    title = str(title_raw)

    status = epic_status_from_position(path, stories_root)
    _warn_on_deprecated_status(path, meta.get("status"), status)

    jira_key_raw = meta.get("jira_key")
    jira_key: str | None = None
    if jira_key_raw is not None and str(jira_key_raw).lower() != "null":
        jira_key = str(jira_key_raw)

    feature_branch = _parse_feature_branch(path, meta.get("feature_branch", False))

    return EpicMeta(
        slug=slug,
        path=path,
        title=title,
        status=status,
        jira_key=jira_key,
        feature_branch=feature_branch,
    )


def _parse_feature_branch(path: Path, raw: object) -> bool:
    """Read an epic marker's ``feature_branch`` flag as a strict boolean.

    An absent key reads ``False`` — the default-branch shape every epic had
    before the flag existed. Anything other than a YAML boolean raises, naming
    the file: ``feature_branch: "true"`` and ``feature_branch: yes-please`` are
    authoring mistakes, and Python truthiness would read the second as opting a
    whole epic's stories onto a branch nobody declared.
    """
    if raw is None:
        return False
    if isinstance(raw, bool):
        return raw
    raise ValueError(
        f"Non-boolean 'feature_branch' value {raw!r} in epic frontmatter: {path}. "
        "Write `feature_branch: true` or `feature_branch: false`, or omit the key."
    )


def _warn_on_deprecated_status(path: Path, status_raw: object, derived: str) -> None:
    """Log the deprecation of a marker's ``status:`` field, non-fatally.

    A recognized value that agrees with position is a one-line deprecation. A
    value that contradicts position — or is not a recognized state at all — is
    logged at error level: it reads as a closure declaration the loop does not
    honor.
    """
    if status_raw is None:
        return
    declared = str(status_raw).strip().lower()
    if declared in EPIC_STATUSES and declared == derived:
        logger.warning(
            "Deprecated 'status' field in epic marker %s — epic state is derived from "
            "position (the done/ tier); remove the field.",
            path,
        )
        return
    logger.error(
        "Deprecated 'status: %s' in epic marker %s contradicts its position (%s by tier) — "
        "the field is ignored; closure is declared in Jira and recorded by position. "
        "Remove the field.",
        status_raw,
        path,
        derived,
    )


def render_body(content: str) -> str:
    """Render the story body for Jira.

    - Strips HTML comments (<!-- ... -->)
    - Converts AC bullets to markdown checkboxes
    """
    # Strip HTML comments (single-line and multi-line)
    rendered = re.sub(r"<!--.*?-->", "", content, flags=re.DOTALL)

    # Convert AC section bullets to checkboxes
    rendered = _convert_ac_to_checkboxes(rendered)

    # Clean up excessive blank lines
    rendered = re.sub(r"\n{3,}", "\n\n", rendered)

    return rendered.strip()


#: The contract sections a Jira reader needs, in template order. Every other
#: ``## `` section (Execution recipe, the two agent YAML blocks, appendices) is
#: read from the story file and stays out of the Jira description.
HUMAN_SECTION_HEADINGS = (
    "Context",
    "Goal",
    "Acceptance criteria",
    "Files",
    "Validation",
    "Out of scope",
    "Dependencies",
)

_H1_RE = re.compile(r"^#\s+\S")
_H2_RE = re.compile(r"^##\s+(?P<name>\S.*?)\s*$")
_FENCE_RE = re.compile(r"^\s*(?P<marker>```|~~~)")
_REQUIREMENT_PREFIX = "**Requirement(s):**"


def human_sections(content: str) -> str:
    """Select the human-facing part of a story body for the Jira description.

    Keeps the H1 line, the ``**Requirement(s):**`` paragraph before the first
    ``## `` heading, and the :data:`HUMAN_SECTION_HEADINGS` sections in document
    order, each running to the next line-start ``## `` heading outside a fenced
    block. A missing section is simply absent; everything else is dropped.
    """
    wanted = {name.casefold() for name in HUMAN_SECTION_HEADINGS}
    preamble: list[str] = []
    sections: list[list[str]] = []
    current: list[str] | None = preamble
    fence: str | None = None

    for line in content.split("\n"):
        fence_match = _FENCE_RE.match(line)
        if fence is None:
            heading = _H2_RE.match(line)
            if heading:
                if heading.group("name").casefold() in wanted:
                    current = [line]
                    sections.append(current)
                else:
                    current = None
                continue
            if fence_match:
                fence = fence_match.group("marker")
        elif fence_match and fence_match.group("marker") == fence:
            fence = None
        if current is not None:
            current.append(line)

    parts = [*_preamble_parts(preamble), *("\n".join(section).strip() for section in sections)]
    return "\n\n".join(part for part in parts if part)


def _preamble_parts(lines: list[str]) -> list[str]:
    """The H1 line and the ``**Requirement(s):**`` paragraph of a body's preamble."""
    parts: list[str] = []
    h1 = next((line.strip() for line in lines if _H1_RE.match(line)), None)
    if h1:
        parts.append(h1)
    for index, line in enumerate(lines):
        if line.strip().startswith(_REQUIREMENT_PREFIX):
            paragraph: list[str] = []
            for follower in lines[index:]:
                if not follower.strip():
                    break
                paragraph.append(follower)
            parts.append("\n".join(paragraph).strip())
            break
    return parts


def _convert_ac_to_checkboxes(content: str) -> str:
    """Convert bullets under '## Acceptance criteria' to markdown checkboxes."""
    lines = content.split("\n")
    result: list[str] = []
    in_ac_section = False

    for line in lines:
        stripped = line.strip()

        # Detect AC section start
        if re.match(r"^##\s+Acceptance\s+criteria", stripped, re.IGNORECASE):
            in_ac_section = True
            result.append(line)
            continue

        # Detect next section (exits AC)
        if in_ac_section and re.match(r"^##\s+", stripped):
            in_ac_section = False

        # Convert bullets to checkboxes inside AC section
        if in_ac_section and re.match(r"^-\s+(?!\[[ x]\])", stripped):
            line = re.sub(r"^(\s*)-\s+", r"\1- [ ] ", line)

        result.append(line)

    return "\n".join(result)


# ---------------------------------------------------------------------------
# Estimate parsing
# ---------------------------------------------------------------------------


def parse_acu_budget(raw: object) -> int | None:
    """An ``acu_budget:`` frontmatter value as a positive int, else None."""
    if isinstance(raw, int) and not isinstance(raw, bool) and raw > 0:
        return raw
    return None


def parse_estimate_hours(estimate: str) -> float | None:
    """Parse an estimate string like '8h' or '24h' into a float."""
    match = re.match(r"^(\d+(?:\.\d+)?)\s*h$", estimate.strip(), re.IGNORECASE)
    if match:
        return float(match.group(1))
    return None


# ---------------------------------------------------------------------------
# Story URL and phase helpers
# ---------------------------------------------------------------------------


def build_story_file_url(
    story: StoryMeta,
    repo_url: str,
    repo_root: Path,
) -> str:
    """Build the GitHub URL for a story file."""
    rel_path = story.path.relative_to(repo_root).as_posix()
    return f"{repo_url}/blob/main/{rel_path}"


def derive_phase(
    story: StoryMeta,
    stories_dir: Path,
    phase_regex: str,
) -> str | None:
    """Derive the phase label from the story file's top-level directory.

    If *phase_regex* is empty, phase labeling is disabled (returns None).
    Otherwise, the first path segment under *stories_dir* is tested
    against the regex via ``re.fullmatch``; if it matches, that segment
    becomes the phase label.
    """
    if not phase_regex:
        return None
    try:
        rel = story.path.relative_to(stories_dir)
    except ValueError:
        return None
    parts = rel.parts
    if parts and re.fullmatch(phase_regex, parts[0]):
        return parts[0]
    return None
