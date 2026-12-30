"""Story metadata data structures and constants.

Extracted from sync_stories_to_jira.py to provide focused, reusable
story model primitives independent of the Jira sync engine.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Default phase regex — matches centralized-pipeline-ui convention.
# Empty string disables phase labeling entirely.
DEFAULT_PHASE_REGEX = r"^phase\d+$"

# Default stories-dir relative path.
DEFAULT_STORIES_DIR = "docs/stories"

# Tier directory names under the stories root. ``done/`` is the retirement tier
# and the only place closure is recorded in git (see :mod:`done_moves`).
DONE_TIER = "done"
STORIES_TIER = "stories"

# Completion sidecar (METH-77). A retired story's process provenance is machine
# readable: ``<slug>.sidecar.json`` sits beside ``<slug>.md``, is written by the
# populator's writeback, and rides the retire move. Sidecars are populator-owned
# — agents and operators never edit them — and nothing is gated on their
# presence: every pre-sidecar story has none, and absence is silent.
SIDECAR_SUFFIX = ".sidecar.json"
SIDECAR_SCHEMA_VERSION = 1

# The sidecar is a JSON document: json.loads/json.dumps round-trippable values
# only, no framework objects.
JsonValue = str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]
SidecarDoc = dict[str, JsonValue]

# The story-format spec version this build of the framework stamps into
# ``executed_under``. Tied to the ``version:`` frontmatter of
# methodology/devin-story-format.md by tests/test_story_sidecar.py — the stamp is
# only meaningful while the two agree.
STORY_FORMAT_SPEC_VERSION = "1.9.0"

# Repo-relative file carrying the adopter's Flywheel version (``v0.11.0``).
FLYWHEEL_VERSION_FILE = Path(".flywheel") / "version"

_JIRA_KEY_RE = re.compile(r"^\s*jira_key:\s*[\"']?([A-Z][A-Z0-9]*-\d+)", re.MULTILINE)
# Authoring-time stamp, when the author (or authoring tooling) recorded one.
# Absent on every story drafted before the sidecar existed, which is normal.
_TEMPLATED_UNDER_RE = re.compile(r"^\s*templated_under:\s*[\"']?([^\"'#\n]*)", re.MULTILINE)

# The post-execution notes section. One heading text, one matcher, one span: the
# gate (:mod:`post_exec_gate`), the done-move sweep (:mod:`done_moves`) and the
# ACU writeback (:mod:`populate_acus`) all read and write through the functions
# below, so "which text is the post-execution block" cannot diverge between them
# again (METH-73/74 each shipped their own matcher; METH-76 unified them).
POST_EXEC_HEADING_TEXT = "Post-execution notes"
POST_EXEC_HEADING = f"## {POST_EXEC_HEADING_TEXT}"

# Deliberately the permissive superset of what the corpus and the templates
# render: any heading level, any casing. Tightening the match is not the point --
# single ownership is, and a story whose heading drifted in casing must still be
# read rather than silently treated as heading-less.
_POST_EXEC_HEADING_RE = re.compile(
    rf"^#{{1,6}}[^\S\n]*{re.escape(POST_EXEC_HEADING_TEXT)}[^\S\n]*$",
    re.MULTILINE | re.IGNORECASE,
)

# The block ends at the next ``##``-or-higher heading. Post-execution notes are
# the template's last section, so on the corpus this bound is EOF; it exists so a
# section appended after the block cannot be read (or written) as part of it.
# ``(?!#)`` keeps a deeper ``###`` subsection inside the block, where it belongs.
# Matched line-by-line rather than by one MULTILINE search because a heading-shaped
# line is only a heading *outside* a fence: the block's own fenced YAML can carry a
# column-0 ``# comment`` line (the migrate-populator-to-v3-service-user story does),
# and bounding there would hide the agent fields below it from both the backfill and
# the retire precondition -- a silent squat.
_NEXT_SECTION_RE = re.compile(r"^#{1,2}(?!#)\s*\S")
_FENCE_RE = re.compile(r"^\s*```")

# The scoping-notes block, source of the executing playbook stamp. The router
# writes ``playbook_version:`` there when it writes one at all: no story authored
# before the key existed carries it, and no writer ships in METH-101, so ``null``
# is the normal value rather than a fault.
SCOPING_NOTES_HEADING_TEXT = "Scoping notes"
_SCOPING_NOTES_HEADING_RE = re.compile(
    rf"^#{{1,6}}[^\S\n]*{re.escape(SCOPING_NOTES_HEADING_TEXT)}\b[^\n]*$",
    re.MULTILINE | re.IGNORECASE,
)
PLAYBOOK_VERSION_KEY = "playbook_version"
AC_VERIFICATION_KEY = "ac_verification_approach"

# ``## Acceptance criteria`` -- the section the scoping block's per-AC mapping
# answers to. Level two only: a deeper heading of the same text is a subsection.
ACCEPTANCE_CRITERIA_HEADING_TEXT = "Acceptance criteria"
_AC_HEADING_RE = re.compile(
    rf"^##[^\S\n]*{re.escape(ACCEPTANCE_CRITERIA_HEADING_TEXT)}[^\S\n]*$",
    re.MULTILINE | re.IGNORECASE,
)
_BULLET_RE = re.compile(r"^(?P<indent>\s*)[-*]\s+(?P<body>.*)$")


def _next_section_start(content: str, start: int) -> int | None:
    """Offset of the first section heading at or after *start*, outside any fence."""
    in_fence = False
    pos = start
    while pos < len(content):
        newline = content.find("\n", pos)
        line_end = len(content) if newline == -1 else newline
        line = content[pos:line_end]
        if _FENCE_RE.match(line):
            in_fence = not in_fence
        elif not in_fence and _NEXT_SECTION_RE.match(line):
            return pos
        pos = line_end + 1
    return None


# ---------------------------------------------------------------------------
# Tier arithmetic
# ---------------------------------------------------------------------------


def relative_parts(path: Path, stories_root: Path) -> tuple[str, ...] | None:
    """Return *path*'s parts relative to *stories_root*, or None if outside it."""
    try:
        return path.resolve(strict=False).relative_to(stories_root.resolve(strict=False)).parts
    except ValueError:
        return None


def is_in_done_tier(path: Path, stories_root: Path) -> bool:
    """True when *path* already sits under the ``done/`` tier."""
    parts = relative_parts(path, stories_root)
    return parts is not None and len(parts) > 0 and parts[0] == DONE_TIER


# ---------------------------------------------------------------------------
# Completion sidecar
# ---------------------------------------------------------------------------


def is_sidecar(path: Path) -> bool:
    """True when *path* names a completion sidecar rather than a story."""
    return path.name.endswith(SIDECAR_SUFFIX)


def sidecar_path_for(story_path: Path) -> Path:
    """The sidecar path beside *story_path* (``<slug>.md`` -> ``<slug>.sidecar.json``)."""
    return story_path.with_name(story_path.name.removesuffix(".md") + SIDECAR_SUFFIX)


def read_flywheel_version(repo_root: Path | None = None) -> str | None:
    """Return the adopter's ``.flywheel/version`` value, or None when absent."""
    base = repo_root if repo_root is not None else Path.cwd()
    version_file = base / FLYWHEEL_VERSION_FILE
    try:
        value = version_file.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return value or None


def templated_under_from_content(content: str) -> str | None:
    """Return a story's authoring-time ``templated_under`` stamp, or None."""
    match = _TEMPLATED_UNDER_RE.search(content)
    if match is None:
        return None
    value = match.group(1).strip()
    return value or None


def _fenced_block_bodies(section: str) -> list[str]:
    """Return the bodies of every fenced block in *section*."""
    blocks: list[str] = []
    current: list[str] | None = None
    for line in section.splitlines():
        if _FENCE_RE.match(line):
            if current is None:
                current = []
            else:
                blocks.append("\n".join(current))
                current = None
            continue
        if current is not None:
            current.append(line)
    if current is not None:
        blocks.append("\n".join(current))
    return blocks


def logical_bullets(section: str) -> list[str]:
    """Return one joined string per top-level bullet in *section*, continuation lines folded in.

    A wrapped bullet is one bullet: reading it line-by-line would hide an anchor that sits
    on the bullet's second line, which is the false-red direction the story lint refuses.
    A bullet indented deeper than the section's first bullet is nested and folds into its
    parent, as a continuation line does. Fenced content is not bullet prose and is skipped.
    """
    bullets: list[list[str]] = []
    top_indent: int | None = None
    in_fence = False
    for line in section.splitlines():
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        bullet = _BULLET_RE.match(line)
        if bullet and (top_indent is None or len(bullet.group("indent")) <= top_indent):
            if top_indent is None:
                top_indent = len(bullet.group("indent"))
            bullets.append([bullet.group("body").strip()])
        elif bullets and line.strip():
            bullets[-1].append(line.strip())
    return [" ".join(parts) for parts in bullets if parts]


def _first_unfenced_match(content: str, pattern: re.Pattern[str]) -> re.Match[str] | None:
    """The first match of *pattern* that does not sit inside a fenced block."""
    in_fence = False
    pos = 0
    for line in content.splitlines(keepends=True):
        if _FENCE_RE.match(line):
            in_fence = not in_fence
        elif not in_fence:
            match = pattern.match(content, pos, pos + len(line.rstrip("\n")))
            if match:
                return match
        pos += len(line)
    return None


def acceptance_criteria_bullets(content: str) -> list[str]:
    """Return the logical bullets of the story's ``## Acceptance criteria`` section.

    An absent section yields an empty list. See :func:`logical_bullets` for the rule.
    """
    heading = _first_unfenced_match(content, _AC_HEADING_RE)
    if heading is None:
        return []
    start = heading.end()
    end = _next_section_start(content, start)
    return logical_bullets(content[start : end if end is not None else len(content)])


def _scoping_yaml_blocks(content: str) -> list[str]:
    """Bodies of the fenced blocks under the last scoping-notes heading."""
    headings = list(_SCOPING_NOTES_HEADING_RE.finditer(content))
    if not headings:
        return []
    start = headings[-1].end()
    next_section = _next_section_start(content, start)
    return _fenced_block_bodies(
        content[start : next_section if next_section is not None else len(content)]
    )


def _entry_text(entry: object) -> str:
    """Render one ``ac_verification_approach`` item as the line its author wrote.

    An unquoted ``- AC 1: unit test`` parses as a one-key mapping, so a mapping is
    rendered back as ``key: value`` rather than as a Python dict repr.
    """
    if isinstance(entry, dict):
        return "; ".join(f"{key}: {value}" for key, value in entry.items())
    return str(entry)


def ac_verification_entries(content: str) -> list[str] | None:
    """Return the scoping block's ``ac_verification_approach`` list, or None.

    Read from the parsed scoping-notes YAML only -- never by scanning the file for
    ``AC n`` text, which story prose carries as examples. Absent block, unparseable
    YAML, an absent key and a non-list value all yield None, the same tolerant read
    :func:`playbook_version_from_content` performs.
    """
    for block in _scoping_yaml_blocks(content):
        if AC_VERIFICATION_KEY not in block:
            continue
        try:
            parsed = yaml.safe_load(block)
        except yaml.YAMLError as exc:
            logger.info("scoping notes: unparseable YAML block, no AC mapping read: %s", exc)
            continue
        if not isinstance(parsed, dict) or AC_VERIFICATION_KEY not in parsed:
            continue
        value = parsed[AC_VERIFICATION_KEY]
        if value is None:
            return []
        if isinstance(value, list):
            return [_entry_text(entry) for entry in value]
        logger.info("scoping notes: %s is %r, not a list", AC_VERIFICATION_KEY, value)
    return None


def playbook_version_from_content(content: str) -> str | None:
    """Return the executing playbook stamp from the scoping-notes block, or None.

    The value is the optional ``playbook_version:`` key of the scoping-notes YAML
    block (``meth-router@1.11.0``). Absent block, absent key, unparseable YAML and
    a non-string value all yield None -- an unreadable stamp is null, never a
    guess -- and every case beyond "simply absent" is logged rather than silent.
    """
    for block in _scoping_yaml_blocks(content):
        if PLAYBOOK_VERSION_KEY not in block:
            continue
        try:
            parsed = yaml.safe_load(block)
        except yaml.YAMLError as exc:
            logger.info("scoping notes: unparseable YAML block, playbook stamp is null: %s", exc)
            continue
        if not isinstance(parsed, dict) or PLAYBOOK_VERSION_KEY not in parsed:
            logger.info(
                "scoping notes: no %s mapping key, playbook stamp is null", PLAYBOOK_VERSION_KEY
            )
            continue
        value = parsed[PLAYBOOK_VERSION_KEY]
        if isinstance(value, str) and value.strip():
            return value.strip()
        logger.info(
            "scoping notes: %s is %r, not a version string -- playbook stamp is null",
            PLAYBOOK_VERSION_KEY,
            value,
        )
    return None


def jira_key_from_content(content: str) -> str | None:
    """Return a story's ``jira_key`` frontmatter value, or None."""
    match = _JIRA_KEY_RE.search(content)
    return match.group(1) if match else None


def build_sidecar_payload(
    story_path: Path,
    content: str,
    *,
    agent_acus: float | str | None = None,
    authoring_acus: float | None = None,
    authoring_sessions: int | None = None,
    session_url: str | None = None,
    session_id: str | None = None,
    session_status: str | None = None,
    flywheel_version: str | None = None,
    written_at: str | None = None,
    outcomes: SidecarDoc | None = None,
) -> SidecarDoc:
    """Build the sidecar document for one story.

    ``templated_under`` is the process version the story was drafted against —
    read from the story's own stamp when it carries one, null otherwise (stories
    predating the stamp have none, and nothing backfills them).
    ``executed_under`` is captured now: the adopter's Flywheel version, the
    story-format spec version this build implements, and the playbook version the
    executing session recorded in its scoping notes (null when it recorded none),
    so completed stories join per playbook release the way defect records
    (``docs/defects/``) join per story slug.

    ``outcomes`` is the story's flow record, derived from the implementation PR by
    the populator (:mod:`methodology_framework.populate_acus`) and passed through
    here unchanged. Every field of it is nullable and the whole block is ``null``
    when no PR could be identified -- a story executed before the block existed,
    a cross-repo implementation, or an unconfigured GitHub credential all read as
    null rather than as a zero.
    """
    return {
        "schema_version": SIDECAR_SCHEMA_VERSION,
        "slug": story_path.name.removesuffix(".md"),
        "jira_key": jira_key_from_content(content),
        "templated_under": {"story_format_spec": templated_under_from_content(content)},
        "executed_under": {
            "flywheel_version": flywheel_version,
            "story_format_spec": STORY_FORMAT_SPEC_VERSION,
            "playbook": playbook_version_from_content(content),
        },
        "executor": {
            "session_url": session_url,
            "session_id": session_id,
            "session_status": session_status,
        },
        "agent_acus": agent_acus,
        "authoring_acus": authoring_acus,
        "authoring_sessions": authoring_sessions,
        "outcomes": outcomes,
        "written_at": written_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def write_story_sidecar(story_path: Path, payload: SidecarDoc) -> Path:
    """Write (or update in place) the sidecar beside *story_path*.

    An existing sidecar is updated rather than replaced: its keys are the base
    and *payload*'s non-null values win, so an authoring-time
    ``templated_under`` stamp already on disk survives a re-run that cannot read
    one from the story file.
    """
    path = sidecar_path_for(story_path)
    merged = _merge_sidecar(_read_sidecar(path), payload)
    merged_text = json.dumps(merged, indent=2, sort_keys=True) + "\n"
    path.write_text(merged_text, encoding="utf-8", newline="\n")
    return path


def read_story_sidecar(story_path: Path) -> SidecarDoc | None:
    """Return the sidecar document beside *story_path*, or None when absent."""
    return _read_sidecar(sidecar_path_for(story_path))


def _read_sidecar(path: Path) -> SidecarDoc | None:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        return None
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _merge_sidecar(
    existing: SidecarDoc | None,
    payload: SidecarDoc,
) -> SidecarDoc:
    if existing is None:
        return payload
    merged = dict(existing)
    for key, value in payload.items():
        current = merged.get(key)
        if isinstance(value, dict) and isinstance(current, dict):
            merged[key] = _merge_sidecar(current, value)
        elif value is not None or key not in merged:
            merged[key] = value
    return merged


# ---------------------------------------------------------------------------
# Post-execution notes block
# ---------------------------------------------------------------------------


def post_exec_block_span(content: str) -> tuple[int, int] | None:
    """Return the ``(start, end)`` offsets of the post-execution notes block.

    The span starts after the **last** post-execution-notes heading -- an
    appended backfill block must win over fossil text above it (METH-73: a
    heading-less pseudo-block flattened out of an old template carried
    ``agent_acus: "pending"`` and vetoed the valid block below it) -- and ends at
    the next ``##``-or-higher heading *outside a fenced region*, or at end of file.

    Returns None when the file carries no such heading. Callers decide what that
    means for them: the done-move sweep degrades to reading the whole file, the
    merge gate declines to judge.
    """
    headings = list(_POST_EXEC_HEADING_RE.finditer(content))
    if not headings:
        return None
    start = headings[-1].end()
    next_section = _next_section_start(content, start)
    return start, next_section if next_section is not None else len(content)


def post_exec_block(content: str) -> str | None:
    """Return the text of the post-execution notes block, or None if there is none."""
    span = post_exec_block_span(content)
    if span is None:
        return None
    return content[span[0] : span[1]]


def post_exec_yaml(content: str) -> dict[str, JsonValue]:
    """Return the parsed YAML mapping of the post-execution notes block.

    The block's first fenced body that parses as a mapping wins; an absent block,
    an absent fence, unparseable YAML and a non-mapping document all yield ``{}``.
    Readers of individual fields (the metrics report's estimate delta and drift
    events) therefore see "absent", never an exception, on the pre-template files
    the corpus still carries.
    """
    block = post_exec_block(content)
    if block is None:
        return {}
    for body in _fenced_block_bodies(block):
        try:
            parsed = yaml.safe_load(body)
        except yaml.YAMLError as exc:
            # Debug, not info: the block's later fences are often prose (drift
            # narratives, pasted output), so a parse failure here is the norm
            # rather than a fault as long as one fence parses.
            logger.debug("post-execution notes: unparseable YAML block: %s", exc)
            continue
        if isinstance(parsed, dict):
            return parsed
    return {}


def split_at_post_exec_block(content: str) -> tuple[str, str, str]:
    """Split *content* into the text before the block, the block, and the text after.

    Writers use this to confine their edits to the block the operator maintains:
    rewriting only the middle element and rejoining leaves fossil fields outside
    the block untouched. A file with no heading yields ``("", content, "")``, so a
    writer degrades to its pre-anchoring whole-file behavior instead of finding
    nothing to write.
    """
    span = post_exec_block_span(content)
    if span is None:
        return "", content, ""
    start, end = span
    return content[:start], content[start:end], content[end:]


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RegressionTest:
    """The test or scenario named by a story's regression declaration."""

    kind: str
    path: str
    name: str


@dataclass
class StoryMeta:
    """Parsed frontmatter + rendered body of a story .md file."""

    slug: str
    path: Path
    title: str
    story_type: str
    labels: list[str]
    requirements: list[str]
    depends_on: list[str]
    parent: str | None
    tasks: list[str]
    estimate: str
    jira_key: str | None
    body: str
    is_canceled: bool = False
    # Epic tagging — populated post-parse by the epic-aware discovery walk
    # (see story_discovery.tag_story_with_epic). ``epic_slug`` is the slug of
    # the nearest ancestor epic directory, or None for flat layouts. Defaults
    # keep flat (non-epic) layouts behaving exactly as before.
    epic_slug: str | None = None
    # Derived from the epic marker's position (the ``done/`` tier), never from
    # frontmatter — Jira is the sole surface where closure is declared.
    epic_closed: bool = False
    # Mirrors the enclosing epic marker's ``feature_branch`` flag: the story's
    # implementation PR targets the epic's ``fb/<epic-slug>`` branch. There is
    # no per-story target-branch field — the shape is a property of the epic.
    epic_feature_branch: bool = False
    # Set by ``waived: true`` frontmatter — exempts a story from the
    # closing-invariant check when its enclosing epic is closed.
    waived: bool = False
    # ``acu_budget:`` frontmatter (METH-158) — the story's ACU budget, overriding the
    # bindings / cohort default the ACU watcher otherwise resolves.
    acu_budget: int | None = None
    # Jira keys the pre-create duplicate search must not report for this story
    # (``dedupe_allow:`` frontmatter, METH-114). Author-managed: it declares a
    # title collision with an existing non-terminal issue deliberate.
    dedupe_allow: list[str] = field(default_factory=list)
    regression_test: RegressionTest | None = None
    has_authoring_stage: bool = False
    authoring_stage: object = None


# Epic states. Derived from a marker's position in the story library: a marker
# under the ``done/`` tier is closed, anything else is open. The deprecated
# ``status:`` frontmatter field used to carry these values; parsing still
# recognizes them to warn when a leftover field contradicts position.
EPIC_OPEN = "open"
EPIC_CLOSED = "closed"
EPIC_STATUSES = (EPIC_OPEN, EPIC_CLOSED)

# Jira label the sync adds to an FB-shaped epic and each of its member stories,
# so the branch shape is visible on the board without reading the marker. Added
# add-only and never removed: the sync does not own labels a human applied.
FEATURE_BRANCH_LABEL = "feature-branch"


@dataclass
class EpicMeta:
    """Parsed frontmatter of an ``epic.md`` file.

    An epic is a directory under the stories root containing an ``epic.md``
    marker file; the stories it groups are its subdirectories/files. An
    ``epic.md`` is never itself returned as a story.
    """

    slug: str
    path: Path
    title: str
    # Position-derived: ``closed`` iff the marker sits under the ``done/`` tier.
    # A ``status:`` key in the marker's frontmatter is deprecated and ignored.
    status: str
    jira_key: str | None = None
    # Declared in the marker's frontmatter: the epic is FB-shaped, i.e. every
    # story under it opens its implementation PR against ``target_branch``
    # instead of the default branch. Absent reads False (the pre-flag shape).
    feature_branch: bool = False

    @property
    def is_closed(self) -> bool:
        return self.status == "closed"

    @property
    def target_branch(self) -> str | None:
        """The branch this epic's implementation PRs target, or None.

        Derived from the slug rather than declared, so the name cannot drift
        from the directory: an FB is exactly one epic. ``None`` for a
        default-branch-shaped epic, which is every epic without the flag.
        """
        return f"fb/{self.slug}" if self.feature_branch else None
