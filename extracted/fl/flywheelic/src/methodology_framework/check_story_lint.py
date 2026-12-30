"""Advisory story lint — the lintable subset of the format spec's authoring rules (METH-99).

The format spec carries several lesson-derived authoring rules that only reviewer
attention enforces. This module gives the *deterministically checkable* subset the
treatment the post-execution-notes gate got in METH-74: a fail-closed CLI that scans the
active story tiers and reports every violation as ``<rule-id>: <path>: <reason>``.

Three rules ship in v1 (authoritative text: the METH-99 story's Appendix A):

* **R1** — a path appearing in two active stories' ``## Files`` sections requires a
  ``depends_on`` edge between them.
* **R2** — a replay/idempotency acceptance criterion requires an out-of-order-delivery
  criterion beside it.
* **R3** — a ``## Validation`` block that invokes a suite states its toolchain floor.

Two more ship at spec 1.5.0 (METH-113):

* **R4** — an acceptance-criteria bullet pairing a named vague phrase with no concrete
  anchor. Both conditions are required, which is what keeps the rule off the AC bullets
  that say "properly" beside an exact command.
* **R5** — story prose citing an unversioned-context external source, the mechanical half
  of methodology requirements § 3.14 ("requirements are the sole door").

One structural rule closes the cohort-gating hole (METH-134):

* **R6** — an active story with ``jira_key: null`` and no parseable ``templated_under``
  stamp. A never-synced story cannot be pre-cohort; the missing stamp means the template
  was retyped.

Two more structural rules catch filing shapes the sync only refuses after merge (METH-147):

* **R7** — a never-synced story (``jira_key: null``) under a closed epic in the ``done/``
  tier. Closed epics never create work, so the sync would refuse it; every retired story
  carries a key, so a null key there is a new story filed in the wrong place.
* **R8** — an active story whose ``depends_on`` names a canceled (``_``-prefixed) story.
  A canceled predecessor resolves nothing, so the dependent would hold in Waiting forever.

Two more ship at spec 1.7.0 (METH-163):

* **R9** — a story's frontmatter ``requirements`` is empty, or cites an id that resolves in
  no entry of the repo's ``REQ_REGISTRY`` (``.flywheel/playbook-bindings.yml``). Cohort-gated
  at 1.7.0. With no registry configured it reports nothing and logs one line per run.
* **R10** — an active story with no ``## Validation`` section, or one that is still the
  template placeholder (comment-only fenced blocks and placeholder or empty prose).
  Structural.

Two more ship at spec 1.8.0 (METH-177):

* **R11** — a ``§ "<text>"`` citation whose nearest preceding backticked ``.md`` path in the
  same bullet or paragraph names a file that does not exist, or one with no heading equal
  to ``<text>`` after whitespace collapse. No path in the unit, or placeholder text, is
  silent. Cohort-gated at 1.8.0.
* **R12** — a backticked ``module.name`` in an acceptance-criteria bullet where
  ``src/methodology_framework/<module>.py`` exists and defines no such top-level name (read
  with ``ast``). Exempt under a ``New `` prefix or a ``(new)`` Files entry; a missing module
  file or a file-extension name is never R12. Cohort-gated at 1.8.0.

Three more at spec 1.8.0 (METH-178):

* **R13** — a ``## Validation`` line invoking an in-repo CLI whose defaults cannot resolve
  in this repo: ``build_playbook`` without ``--body``/``--bindings`` when the default path
  is absent under the repo root, or ``bootstrap_jira`` without its ``required=True``
  ``--project-key``/``--jira-host``. Repo-aware: where the defaults exist the bare form is
  silent. A line ``shlex`` cannot tokenize is silent. Cohort-gated at 1.8.0.
* **R14** — one ``jira_key`` carried by two or more files anywhere under the stories root,
  every tier included, reported once per key on the lexically first path. Structural.
* **R15** — an active story's ``labels:`` entry that is sync-managed (``feature-branch``),
  the reserved trigger label, or ``!``-prefixed, compared case-insensitively. Structural.

Four opt-in rules ship at spec 1.9.0 (METH-226): R16 separates test-folder and
code paths, R17 keeps Gherkin in test stories unless it names the code story's
scenario regression, and R18 requires the regression name in Acceptance criteria.
R16–R18 apply to the 1.9.0 cohort. R19 checks that blocked feature scenarios
reference an open story, regardless of story cohort.

R20 reports any ``authoring_stage`` outside draft mode, or any value other than
``outline`` in draft mode. It is structural and covers every story tier. A valid
draft outline is exempt from rules specific to Acceptance criteria or Validation.

Two properties matter more than coverage:

* **Cohort gating.** A rule applies only to stories whose ``templated_under`` stamp is at
  or above the spec version that introduced it, so a story authored before a rule existed
  is never flagged. A story with no stamp is exempt from the gated rules and the
  exemption is logged rather than silent; when that story is also never synced, R6
  reports it.
* **False-red direction.** When a rule's precondition is ambiguous for a story, the rule
  does not fire. Triggers are narrow named keywords, never semantic inference: a false red
  on a filing-shaped PR is the incident class METH-80 existed for.

The lint reads only the repo — no credentials, no Jira. It never runs R1–R6, R9–R13 or R15
over the ``done/`` tier or ``_``-prefixed (canceled) stories: R7 reads only done-tier
frontmatter ``jira_key`` under closed epics, R8 reads only canceled filenames, and R14 reads
only frontmatter ``jira_key`` across every tier.
"""

from __future__ import annotations

import argparse
import ast
import logging
import re
import shlex
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path, PurePath

import yaml

from methodology_framework.build_playbook import (
    BindingConfigError,
    TestStoryConfig,
    extract_test_story_config,
    load_bindings_config,
)
from methodology_framework.jira_fields import RESERVED_TRIGGER_LABEL
from methodology_framework.post_exec_gate import is_default_post_exec_block
from methodology_framework.pr_story_guard import path_is_within
from methodology_framework.story_discovery import get_all_story_files, is_epic_marker
from methodology_framework.story_model import (
    DEFAULT_STORIES_DIR,
    DONE_TIER,
    RegressionTest,
    is_in_done_tier,
    logical_bullets,
    templated_under_from_content,
)
from methodology_framework.story_parser import parse_story_file, parse_story_frontmatter

logger = logging.getLogger(__name__)

# A file that cannot be read or parsed is a reported violation, not a skip: the lint is
# fail-closed, so a story it cannot judge is never silently green.
PARSE_RULE_ID = "PARSE"

R1 = "R1"
R2 = "R2"
R3 = "R3"
R4 = "R4"
R5 = "R5"
R6 = "R6"
R7 = "R7"
R8 = "R8"
R9 = "R9"
R10 = "R10"
R11 = "R11"
R12 = "R12"
R13 = "R13"
R14 = "R14"
R15 = "R15"
R16 = "R16"
R17 = "R17"
R18 = "R18"
R19 = "R19"
R20 = "R20"

_DRAFT_OUTLINE_EXEMPT_RULES = frozenset({R2, R3, R4, R10, R12, R13, R17, R18})

# Each cohort-gated rule's floor: the story-format spec version that introduced it.
# ``None`` means the rule has no story-cohort gate.
RULE_COHORT_FLOORS: dict[str, str | None] = {
    R1: None,
    R2: "1.2.0",
    R3: "1.3.0",
    R4: "1.5.0",
    R5: "1.5.0",
    R6: None,
    R7: None,
    R8: None,
    R9: "1.7.0",
    R10: None,
    R11: "1.8.0",
    R12: "1.8.0",
    R13: "1.8.0",
    R14: None,
    R15: None,
    R16: "1.9.0",
    R17: "1.9.0",
    R18: "1.9.0",
    R19: None,
    R20: None,
}

_FILES_HEADING = "Files"
_AC_HEADING = "Acceptance criteria"
_VALIDATION_HEADING = "Validation"

_AC_SCENARIO_RE = re.compile(r"^Scenario:\s*(.*)$")
_AC_TAG_PREFIXES = ("@story:", "@REQ-")
_FEATURE_SCENARIO_RE = re.compile(r"^(?:Scenario(?: Outline| Template)?|Example):\s*(.*)$")
TEST_STORY_LINT_OFF = "test-story lint is off"

_BULLET_RE = re.compile(r"^\s*[-*]\s+(?P<body>.*)$")
_BACKTICKED_RE = re.compile(r"`(?P<path>[^`]+)`")
_NEW_ANNOTATION_RE = re.compile(r"\(\s*new\s*\)", re.IGNORECASE)

# Bullets naming an index file are ignored for pairing: the spec's additive-index-file
# exemption — two stories both appending to a README are not competing for the same code.
_INDEX_BASENAMES = frozenset({"readme.md", "index.md"})

_REPLAY_RE = re.compile(r"replay|idempoten", re.IGNORECASE)
_OUT_OF_ORDER_RE = re.compile(r"out-of-order|out of order|monotonic|stale", re.IGNORECASE)

_SUITE_INVOCATION_RE = re.compile(r"pytest|npm test|docker compose exec", re.IGNORECASE)
_FLOOR_NOTE_RE = re.compile(r"floor|requires-python|uv venv|PYTHONPATH|install-free")

_FENCE_RE = re.compile(r"^\s*```")
_SECTION_HEADING_RE = re.compile(r"^(?P<hashes>#{1,6})[^\S\n]*(?P<text>.+?)[^\S\n]*$")

_R2_REASON = (
    "acceptance criteria mention replay/idempotency without an out-of-order-delivery "
    'criterion beside them (out-of-order, monotonic or "stale") — '
    'methodology/devin-story-format.md § "Style notes"'
)
_R3_REASON = (
    "Validation invokes a test suite without stating its toolchain floor "
    "(a floor / requires-python / uv venv / PYTHONPATH / install-free comment) — "
    "story-format 1.3.0 environment leg"
)

# R4 — the named vague phrases. A phrase here is a trigger, never a verdict: the bullet
# fires only when it *also* carries no concrete anchor, so "exits properly with code `2`"
# stays silent. Extend the list with observed phrases; never with semantic inference.
_VAGUE_AC_PHRASES: tuple[str, ...] = (
    "works correctly",
    "works as expected",
    "behaves as expected",
    "handles gracefully",
    "gracefully handles",
    "is improved",
    "looks right",
    "matches the spec",
    "properly",
)

# R4 — what counts as a concrete anchor: a backticked token, a path-like token, a
# filename, a number, or a snake_case field name. Any one of them suppresses the rule.
_CONCRETE_ANCHOR_RE = re.compile(
    r"`[^`]+`"
    r"|[\w.-]+/[\w./*-]+"
    r"|\b[\w-]+\.[a-z]{2,5}\b"
    r"|\d"
    r"|\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b"
)

_R4_REASON_PREFIX = (
    "acceptance criteria bullet is vague with no concrete anchor beside it "
    "(no path, backticked token, command, number or field name): "
)
_R4_REASON_SUFFIX = ' — methodology/devin-story-format.md § "Style notes"'

# R5 — hosts whose content is unversioned human context: chat threads, meeting notes,
# collaborative drafts. Citing one in a story body is what methodology requirements
# § 3.14 ("requirements are the sole door for external context", SAB-2) forbids; the
# content has to be promoted into a REQ row, a spec section or a decision record first.
#
# Deny list, not allowlist, per the module's when-in-doubt-don't-fire rule: public
# trackers and code hosts are versioned, citable referents (the corpus legitimately cites
# upstream issues like anthropics/claude-code#67198) and must never fire. Adopters extend
# this one constant with their own internal chat hosts.
#
# Known looseness: Confluence is deliberately absent. The mechanical check cannot tell a
# requirements-registry page from an arbitrary one, so Confluence never fires here and the
# registry distinction stays a review-time question (§ 3.14's operational rule).
_EXTERNAL_SOURCE_DENY_HOSTS: frozenset[str] = frozenset(
    {
        "slack.com",  # any workspace subdomain, plus files.slack.com
        "teams.microsoft.com",
        "teams.live.com",
        "sharepoint.com",  # Teams/SharePoint chat and meeting-notes surfaces
        "docs.google.com",
        "drive.google.com",
        "meet.google.com",
        "zoom.us",
        "discord.com",
    }
)

# The two audit blocks are out of R5's scan scope by construction: the router writes an
# ``agent_session_url`` into them, which is an external host by design.
_R5_EXCLUDED_HEADINGS = frozenset({"Scoping notes (pre-execution)", "Post-execution notes"})

_URL_RE = re.compile(r"https?://(?P<host>[^/\s)>\]}\"'`,]+)", re.IGNORECASE)

_R5_REASON_PREFIX = "story prose cites unversioned-context external source(s) "
_R5_REASON_SUFFIX = (
    " — methodology requirements § 3.14 makes registered requirements the sole door for "
    "external context; promote the content into a REQ row, spec section or decision "
    "record and cite that"
)

_R6_REASON = (
    "never-synced story (jira_key: null) with no templated_under stamp — copy "
    "methodology/templates/story.md, never retype the frontmatter"
)
_R7_REASON = (
    "never-synced story (jira_key: null) under a done/ epic — closed epics never create "
    "work; file it under an open epic or flat"
)
BINDINGS_PATH = PurePath(".flywheel") / "playbook-bindings.yml"
REGISTRY_KEY = "REQ_REGISTRY"
REGISTRY_MODES = ("literal", "section")

R9_UNCONFIGURED = f"{R9}: unconfigured — add {REGISTRY_KEY} to {BINDINGS_PATH.as_posix()}"
_R9_EMPTY_REASON = (
    f"requirements is empty — cite at least one id from the registry "
    f"({REGISTRY_KEY} in {BINDINGS_PATH.as_posix()})"
)
_R9_UNRESOLVED_REASON = (
    "requirement id '{req_id}' resolves in no configured registry entry (searched: {searched})"
)

# R9 ``section`` mode: the first token after the hashes is the section number, at any
# heading level — ``## 4. Functional`` is ``4``, ``### 3.14 Requirements …`` is ``3.14``.
_NUMBERED_HEADING_RE = re.compile(r"^#{1,6}\s+(?P<number>\d+(?:\.\d+)*)\b")
# …or a line opening with a bold clause leader — ``**5.2 Title.** …`` or ``**3.11** …``.
_BOLD_CLAUSE_RE = re.compile(r"^\*\*(?P<number>\d+(?:\.\d+)*)\b")
_SECTION_NUMBER_RE = re.compile(r"\d+(?:\.\d+)*")

_R10_REASON = (
    "## Validation is missing or still the template placeholder — a reviewer must have "
    "commands to run"
)
_VALIDATION_PLACEHOLDER = "Expected: <plain-prose description of expected output>."

# R11 — the audit blocks are router-written YAML, never citations an author made.
_R11_EXCLUDED_HEADINGS = _R5_EXCLUDED_HEADINGS
_FRONTMATTER_RE = re.compile(r"\A---\n.*?\n---[^\S\n]*(?:\n|\Z)", re.DOTALL)
_CITATION_RE = re.compile(r'§ "(?P<text>[^"]*)"')
_UNIT_BULLET_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
_WHITESPACE_RE = re.compile(r"\s+")
_R11_MISSING_HEADING_REASON = (
    'section "{text}" not found in {path} — cite the heading verbatim or fix the path'
)
_R11_MISSING_FILE_REASON = "cited file {path} does not exist"

# R12 — the package the rule resolves ``module.name`` against. An adopter with another
# layout has no file here, so the rule is inactive there rather than guessing a root.
R12_PACKAGE_ROOT = PurePath("src") / "methodology_framework"
R12_INACTIVE = f"{R12}: no package at {R12_PACKAGE_ROOT.as_posix()} — rule inactive"
_NAMED_CODE_RE = re.compile(
    r"^(?P<module>[a-z_][a-z0-9_]*)\.(?P<name>[A-Za-z_][A-Za-z0-9_]*)(?:\(.*\))?$"
)
# A ``<name>`` that is one of these is a file name (``check_story_lint.py``), never code.
R12_FILE_EXTENSIONS: tuple[str, ...] = ("py", "md", "yml", "yaml", "json", "toml", "txt", "lock")
_NEW_PREFIX_RE = re.compile(r"\b[Nn]ew $")
_R12_REASON = (
    "{module}.{name} is not defined in {path} — name the function the module has, or mark it new"
)

# R13 — in-repo entrypoints whose flags a Validation line must carry. Each flag pairs with
# its default path (``build_playbook.BODY_PATH`` / ``CONFIG_PATH``): the flag is owed only
# when that default does not exist under the repo root. ``None`` means the flag has no
# default — ``required=True`` in ``bootstrap_jira.build_parser`` — so it is always owed.
R13_ENTRYPOINT_FLAGS: dict[str, tuple[tuple[str, PurePath | None], ...]] = {
    "methodology_framework.build_playbook": (
        ("--body", PurePath("methodology") / "playbooks" / "router-base.body.md"),
        ("--bindings", PurePath(".flywheel") / "playbook-bindings.yml"),
    ),
    "methodology_framework.bootstrap_jira": (
        ("--project-key", None),
        ("--jira-host", None),
    ),
}
_R13_DEFAULT_ABSENT = "{flag} (default {path} does not exist in this repo)"
_R13_REASON_PREFIX = "Validation invokes {entrypoint} without "

# R14 — the shape of a real Jira key; ``null`` and placeholders never participate.
_JIRA_KEY_RE = re.compile(r"^[A-Z][A-Z0-9]+-[0-9]+$")
_R14_REASON = (
    "jira_key {key} is also carried by {others} — one file per ticket; retire or re-key "
    "the duplicates"
)

# R15 — labels the sync owns. Authored, the sync strips them every run; the reserved
# trigger label and ``!``-prefixed labels are Devin pickup triggers (``jira_fields``).
SYNC_MANAGED_LABELS: tuple[str, ...] = ("feature-branch",)
_R15_REASON = (
    "label '{label}' is sync-managed — the sync strips it every run; remove it from labels:"
)

_R8_REASON = (
    "depends_on names canceled story '{slug}' — the dependency can never resolve; "
    "drop or replace it"
)


@dataclass(frozen=True)
class Violation:
    """One reported rule violation, rendered as ``<rule-id>: <path>: <reason>``."""

    rule_id: str
    path: str
    reason: str

    def render(self) -> str:
        return f"{self.rule_id}: {self.path}: {self.reason}"


@dataclass(frozen=True)
class LintStory:
    """An active-tier story the lint could read and parse."""

    path: Path
    display: str
    slug: str
    content: str
    depends_on: tuple[str, ...]
    templated_under: str | None
    jira_key: str | None
    requirements: tuple[str, ...] = ()
    labels: tuple[str, ...] = ()
    regression_test: RegressionTest | None = None
    is_draft_outline: bool = False


@dataclass(frozen=True)
class RegistryEntry:
    """One ``REQ_REGISTRY`` entry: a repo-relative file and how ids resolve in it."""

    path: str
    mode: str
    prefix: str | None = None

    def describe(self) -> str:
        return (
            f"{self.path} ({self.mode}, {self.prefix})"
            if self.prefix
            else f"{self.path} ({self.mode})"
        )


def _sections(content: str) -> dict[str, str]:
    """Map heading text -> section body for every markdown heading in *content*.

    Heading-shaped lines inside a fence are not headings (a Validation block's shell
    ``# comment`` at column 0 is the common case), so the walk tracks fences — the same
    reason :mod:`methodology_framework.story_model` bounds its block line-by-line.
    """
    sections: dict[str, list[str]] = {}
    current: list[str] | None = None
    in_fence = False
    for line in content.splitlines():
        if _FENCE_RE.match(line):
            in_fence = not in_fence
        elif not in_fence:
            heading = _SECTION_HEADING_RE.match(line)
            if heading:
                current = sections.setdefault(heading.group("text"), [])
                continue
        if current is not None:
            current.append(line)
    return {text: "\n".join(lines) for text, lines in sections.items()}


def _fenced_blocks(section: str) -> list[str]:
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


def _parse_spec_version(value: str) -> tuple[int, ...] | None:
    """Parse a dotted spec version into comparable integers, or None if not one.

    Comparison is semantic, not lexical: ``1.10.0`` is above ``1.2.0``.
    """
    parts = value.strip().lstrip("v").split(".")
    if not parts or not all(part.isdigit() for part in parts):
        return None
    return tuple(int(part) for part in parts)


def rule_applies(rule_id: str, story: LintStory) -> bool:
    """True when the draft-outline exemption and cohort floor admit *story*.

    A story with no (or an unreadable) ``templated_under`` stamp is exempt from every
    cohort-gated rule, and the exemption is logged: silence here would make a whole
    cohort of never-linted stories invisible.
    """
    if story.is_draft_outline and rule_id in _DRAFT_OUTLINE_EXEMPT_RULES:
        return False
    floor = RULE_COHORT_FLOORS[rule_id]
    if floor is None:
        return True
    if story.templated_under is None:
        logger.info(
            "%s: exempt from %s — no templated_under stamp (%s)",
            story.display,
            rule_id,
            "pre-cohort story" if story.jira_key is not None else "never synced; R6 reports it",
        )
        return False
    stamped = _parse_spec_version(story.templated_under)
    if stamped is None:
        logger.info(
            "%s: exempt from %s — templated_under %r is not a dotted spec version",
            story.display,
            rule_id,
            story.templated_under,
        )
        return False
    floor_version = _parse_spec_version(floor)
    assert floor_version is not None  # RULE_COHORT_FLOORS carries literals only
    if stamped < floor_version:
        logger.info(
            "%s: exempt from %s — templated_under %s is below the rule's %s floor",
            story.display,
            rule_id,
            story.templated_under,
            floor,
        )
        return False
    return True


def _display_path(path: Path, root: Path) -> str:
    try:
        return path.resolve(strict=False).relative_to(root.resolve(strict=False)).as_posix()
    except ValueError:
        return path.as_posix()


def _is_active_story(path: Path, stories_root: Path) -> bool:
    return not is_in_done_tier(path, stories_root) and not path.name.startswith("_")


def active_story_files(stories_root: Path) -> list[Path]:
    """Story files under the active tiers: never ``done/``, never ``_``-prefixed."""
    return [
        path for path in get_all_story_files(stories_root) if _is_active_story(path, stories_root)
    ]


def _under_done_epic(path: Path, stories_root: Path) -> bool:
    """True when a directory between *path* and the ``done/`` tier holds an epic marker."""
    done_root = (stories_root / DONE_TIER).resolve(strict=False)
    directory = path.resolve(strict=False).parent
    while directory != done_root and directory.is_relative_to(done_root):
        if any(is_epic_marker(child) for child in directory.glob("*.md")):
            return True
        directory = directory.parent
    return False


def done_tier_null_key_files(stories_root: Path) -> list[Path]:
    """R7 discovery — never-synced story files under a closed epic in the ``done/`` tier.

    Deliberately separate from :func:`active_story_files`: widening that would expose
    done-tier stories to R1–R6. Only stories under an epic marker count — the epic-less
    ``done/stories/`` and legacy directories are not closed epics. A file whose
    frontmatter cannot be parsed is skipped (logged): the false-red direction.
    """
    found: list[Path] = []
    for path in get_all_story_files(stories_root):
        if path.name.startswith("_") or not is_in_done_tier(path, stories_root):
            continue
        if not _under_done_epic(path, stories_root):
            continue
        try:
            meta = parse_story_file(path)
        except Exception:  # noqa: BLE001 - an unjudgeable done-tier file never fires R7
            logger.info("%s: skipped by R7 — unparseable frontmatter", path)
            continue
        if meta.jira_key is None:
            found.append(path)
    return found


def check_never_synced_under_done_epic(stories_root: Path, display_root: Path) -> list[Violation]:
    """R7 — one violation per never-synced story under a closed ``done/`` epic."""
    return [
        Violation(R7, _display_path(path, display_root), _R7_REASON)
        for path in done_tier_null_key_files(stories_root)
    ]


def canceled_slugs(stories_root: Path) -> frozenset[str]:
    """Slugs that exist only in canceled form anywhere under *stories_root*.

    The slug is the file stem with its ``_`` prefix stripped — the stem rule
    :func:`methodology_framework.story_parser.parse_story_file` uses. A slug that also has
    a live (non-canceled) story file still resolves, so it is not counted.
    """
    canceled: set[str] = set()
    live: set[str] = set()
    for path in get_all_story_files(stories_root):
        if path.name.startswith("_"):
            canceled.add(path.stem.lstrip("_"))
        else:
            live.add(path.stem)
    return frozenset(canceled - live)


def check_canceled_dependencies(story: LintStory, canceled: frozenset[str]) -> list[Violation]:
    """R8 — one violation per ``depends_on`` slug that names a canceled story.

    A slug matching nothing is not R8: that is the sync's ``dep_unresolved``, legitimate
    while the predecessor rides a companion PR.
    """
    return [
        Violation(R8, story.display, _R8_REASON.format(slug=slug))
        for slug in story.depends_on
        if slug in canceled
    ]


def _authoring_stage_violation(display: str, draft: bool, stage: object) -> Violation | None:
    if not draft:
        return Violation(R20, display, "authoring_stage is only allowed in draft pull requests")
    if stage != "outline":
        return Violation(R20, display, "authoring_stage must be 'outline' in draft mode")
    return None


def _check_frontmatter_authoring_stage(content: str, display: str, draft: bool) -> list[Violation]:
    try:
        meta = parse_story_frontmatter(content)
    except (ValueError, yaml.YAMLError):
        return []
    if "authoring_stage" in meta:
        if violation := _authoring_stage_violation(display, draft, meta["authoring_stage"]):
            return [violation]
    return []


def load_stories(
    stories_root: Path, display_root: Path, *, draft: bool = False
) -> tuple[list[LintStory], list[Violation]]:
    """Parse active stories and check the authoring stage across all tiers."""
    stories: list[LintStory] = []
    violations: list[Violation] = []
    for path in get_all_story_files(stories_root):
        display = _display_path(path, display_root)
        active = _is_active_story(path, stories_root)
        try:
            content = path.read_text(encoding="utf-8")
        except OSError as exc:
            if active:
                violations.append(
                    Violation(PARSE_RULE_ID, display, f"unreadable story file: {exc}")
                )
            continue
        except UnicodeDecodeError as exc:
            if active:
                violations.append(
                    Violation(PARSE_RULE_ID, display, f"undecodable story file: {exc}")
                )
            continue
        if not active:
            violations.extend(_check_frontmatter_authoring_stage(content, display, draft))
            continue
        try:
            meta = parse_story_file(path)
        except Exception as exc:  # noqa: BLE001 - fail closed on any parse failure
            violations.append(
                Violation(PARSE_RULE_ID, display, f"unparseable story file: {exc}".rstrip())
            )
            violations.extend(_check_frontmatter_authoring_stage(content, display, draft))
            continue
        is_draft_outline = False
        if meta.has_authoring_stage:
            if violation := _authoring_stage_violation(display, draft, meta.authoring_stage):
                violations.append(violation)
            else:
                is_draft_outline = True
        stories.append(
            LintStory(
                path=path,
                display=display,
                slug=meta.slug,
                content=content,
                depends_on=tuple(meta.depends_on),
                templated_under=templated_under_from_content(content),
                jira_key=meta.jira_key,
                requirements=tuple(meta.requirements),
                labels=tuple(meta.labels),
                regression_test=meta.regression_test,
                is_draft_outline=is_draft_outline,
            )
        )
    return stories, violations


def files_bullets(content: str) -> list[tuple[str, bool]]:
    """Return ``(path, marked_new)`` for every path bullet in ``## Files``.

    The path portion is the bullet's first backticked token — the shape every story in the
    corpus uses — with index-file bullets dropped per the additive-index-file exemption. A
    bullet with no backticked token names no path and is ignored rather than guessed at.
    """
    return [
        (path, marked_new)
        for path, marked_new in listed_file_bullets(content)
        if ("/" in path or "." in path) and PurePath(path).name.lower() not in _INDEX_BASENAMES
    ]


def listed_file_bullets(content: str) -> list[tuple[str, bool]]:
    """Return the path and new-file marker from each literal Files declaration."""
    section = _sections(content).get(_FILES_HEADING)
    if section is None:
        return []
    bullets: list[tuple[str, bool]] = []
    for line in section.splitlines():
        bullet = _BULLET_RE.match(line)
        if not bullet:
            continue
        body = bullet.group("body")
        token = _BACKTICKED_RE.search(body)
        if not token:
            continue
        candidate = token.group("path").strip()
        if candidate:
            bullets.append((candidate, bool(_NEW_ANNOTATION_RE.search(body))))
    return bullets


def _snippet(text: str, limit: int = 70) -> str:
    """A stable, short rendering of a bullet for the worklist line."""
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 1].rstrip() + "…"


def check_ac_concreteness(story: LintStory) -> list[Violation]:
    """R4 — an AC bullet with a named vague phrase and no concrete anchor.

    Both conditions are required. One entry per story names the offending bullets, the
    one-entry-per-story shape R2 and R3 already use.
    """
    section = _sections(story.content).get(_AC_HEADING)
    if section is None:
        return []
    offenders: list[str] = []
    for bullet in logical_bullets(section):
        lowered = bullet.lower()
        phrase = next((p for p in _VAGUE_AC_PHRASES if p in lowered), None)
        if phrase is None or _CONCRETE_ANCHOR_RE.search(bullet):
            continue
        offenders.append(f'"{phrase}" in "{_snippet(bullet)}"')
    if not offenders:
        return []
    return [
        Violation(R4, story.display, _R4_REASON_PREFIX + "; ".join(offenders) + _R4_REASON_SUFFIX)
    ]


def _denied_host(host: str) -> bool:
    """True when *host* is, or is a subdomain of, a deny-listed unversioned-context host."""
    candidate = host.lower().split("@")[-1].split(":")[0].rstrip(".")
    return any(
        candidate == denied or candidate.endswith(f".{denied}")
        for denied in _EXTERNAL_SOURCE_DENY_HOSTS
    )


def check_external_sources(story: LintStory) -> list[Violation]:
    """R5 — story prose citing a deny-listed unversioned-context host (§ 3.14)."""
    hosts = {
        match.group("host").lower()
        for heading, section in _sections(story.content).items()
        if heading not in _R5_EXCLUDED_HEADINGS
        for match in _URL_RE.finditer(section)
        if _denied_host(match.group("host"))
    }
    if not hosts:
        return []
    return [
        Violation(
            R5,
            story.display,
            _R5_REASON_PREFIX + ", ".join(sorted(hosts)) + _R5_REASON_SUFFIX,
        )
    ]


def is_not_yet_executed(story: LintStory, repo_root: Path) -> bool:
    """The repo-local legs of the router's compound not-yet-executed test.

    Two legs: the post-execution notes are still at template default, and no file the
    story's ``Files`` block marks ``(new)`` exists in the checkout. The Jira leg is
    deliberately dropped — the lint holds no credentials — and dropping it can only
    suppress a report, never create one.
    """
    if not is_default_post_exec_block(story.content):
        return False
    for candidate, marked_new in files_bullets(story.content):
        if marked_new and (repo_root / candidate).exists():
            return False
    return True


def check_file_overlap(stories: list[LintStory], repo_root: Path) -> list[Violation]:
    """R1 — a path in two not-yet-executed stories' ``Files`` sections needs ``depends_on``."""
    candidates = [
        (story, {path for path, _ in files_bullets(story.content)})
        for story in stories
        if rule_applies(R1, story) and is_not_yet_executed(story, repo_root)
    ]
    violations: list[Violation] = []
    for (left, left_paths), (right, right_paths) in combinations(candidates, 2):
        shared = sorted(left_paths & right_paths)
        if not shared:
            continue
        if left.slug in right.depends_on or right.slug in left.depends_on:
            continue
        for story, other in ((left, right), (right, left)):
            violations.append(
                Violation(
                    R1,
                    story.display,
                    f"shares {', '.join(shared)} with open story '{other.slug}' and neither "
                    "story's depends_on names the other",
                )
            )
    return violations


def check_replay_ac(story: LintStory) -> list[Violation]:
    """R2 — a replay/idempotency criterion needs an out-of-order criterion beside it."""
    section = _sections(story.content).get(_AC_HEADING)
    if section is None or not _REPLAY_RE.search(section):
        return []
    if _OUT_OF_ORDER_RE.search(section):
        return []
    return [Violation(R2, story.display, _R2_REASON)]


def check_validation_floor(story: LintStory) -> list[Violation]:
    """R3 — a suite-invoking ``Validation`` block states its toolchain floor."""
    section = _sections(story.content).get(_VALIDATION_HEADING)
    if section is None:
        return []
    for block in _fenced_blocks(section):
        if not _SUITE_INVOCATION_RE.search(block):
            continue
        comments = [line for line in block.splitlines() if line.lstrip().startswith("#")]
        if any(_FLOOR_NOTE_RE.search(comment) for comment in comments):
            continue
        return [Violation(R3, story.display, _R3_REASON)]
    return []


def check_unstamped_never_synced(story: LintStory) -> list[Violation]:
    """R6 — a never-synced story with no parseable ``templated_under`` stamp.

    Structural: the rule is about the stamp, so it cannot be gated on it. A story that
    carries a ``jira_key`` has been synced and may be genuinely pre-cohort; one with
    ``jira_key: null`` is new work that skipped the template.
    """
    if story.jira_key is not None:
        return []
    if _parse_spec_version(story.templated_under or "") is not None:
        return []
    return [Violation(R6, story.display, _R6_REASON)]


def _read_lint_bindings(
    repo_root: Path,
) -> tuple[dict[str, object], TestStoryConfig | None, list[Violation]]:
    display = BINDINGS_PATH.as_posix()
    path = _contained_path(repo_root, display)
    if path is None or not path.is_file():
        return {}, TestStoryConfig("off"), []
    try:
        text = path.read_text(encoding="utf-8")
        config = load_bindings_config(text)
    except (OSError, UnicodeDecodeError, BindingConfigError) as exc:
        return {}, None, [Violation(PARSE_RULE_ID, display, f"unreadable bindings file: {exc}")]
    try:
        return config, extract_test_story_config(text), []
    except BindingConfigError as exc:
        return config, None, [Violation(PARSE_RULE_ID, display, str(exc))]


def _registry_from_bindings(
    config: dict[str, object],
) -> tuple[list[RegistryEntry], list[Violation]]:
    """``REQ_REGISTRY`` is empty when unconfigured; malformed entries fail lint."""
    display = BINDINGS_PATH.as_posix()
    raw = config.get(REGISTRY_KEY)
    if raw is None or raw == []:
        return [], []
    if not isinstance(raw, list):
        return [], [Violation(PARSE_RULE_ID, display, f"{REGISTRY_KEY} must be a list of entries")]
    entries: list[RegistryEntry] = []
    errors: list[Violation] = []
    for index, item in enumerate(raw):
        problem = _registry_entry_problem(item)
        if problem:
            errors.append(Violation(PARSE_RULE_ID, display, f"{REGISTRY_KEY}[{index}] {problem}"))
            continue
        assert isinstance(item, dict)
        prefix = item.get("prefix")
        entries.append(RegistryEntry(item["path"], item["mode"], str(prefix) if prefix else None))
    return (entries, []) if not errors else ([], errors)


def _contained_path(repo_root: Path, relative: str) -> Path | None:
    """*relative* resolved under *repo_root*, or None when it would escape the root."""
    root = repo_root.resolve(strict=False)
    candidate = (root / relative).resolve(strict=False)
    return candidate if candidate.is_relative_to(root) else None


def _registry_entry_problem(item: object) -> str | None:
    if not isinstance(item, dict):
        return "must be a mapping {path, mode, prefix}"
    if not isinstance(item.get("path"), str) or not item["path"].strip():
        return "needs a repo-relative path"
    if PurePath(item["path"]).is_absolute() or ".." in PurePath(item["path"]).parts:
        return "path must stay inside the repo (relative, no '..')"
    if item.get("mode") not in REGISTRY_MODES:
        return f"mode must be one of {', '.join(REGISTRY_MODES)}"
    if item["mode"] == "section" and not (
        isinstance(item.get("prefix"), str) and item["prefix"].strip()
    ):
        return "needs a prefix in section mode"
    return None


def _section_numbers(text: str) -> frozenset[str]:
    """Every heading's or bold clause leader's leading number; fenced lines are neither."""
    numbers: set[str] = set()
    in_fence = False
    for line in text.splitlines():
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        clause = _NUMBERED_HEADING_RE.match(line) or _BOLD_CLAUSE_RE.match(line)
        if clause:
            numbers.add(clause.group("number"))
    return frozenset(numbers)


def _resolves(req_id: str, entry: RegistryEntry, text: str) -> bool:
    if entry.mode == "literal":
        return re.search(rf"(?<![\w-]){re.escape(req_id)}(?![\w-]|\.\d)", text) is not None
    head = f"{entry.prefix}-"
    if not req_id.startswith(head):
        return False
    number = req_id[len(head) :]
    return _SECTION_NUMBER_RE.fullmatch(number) is not None and number in _section_numbers(text)


def check_requirements_resolve(
    story: LintStory, registry: list[tuple[RegistryEntry, str]]
) -> list[Violation]:
    """R9 — ``requirements`` is non-empty and every id resolves in a registry entry.

    *registry* pairs each entry with its file's text (empty when the file is missing, so
    nothing resolves there). Ids come from frontmatter only, never from the body.
    """
    if not story.requirements:
        return [Violation(R9, story.display, _R9_EMPTY_REASON)]
    searched = ", ".join(entry.describe() for entry, _ in registry)
    return [
        Violation(
            R9, story.display, _R9_UNRESOLVED_REASON.format(req_id=req_id, searched=searched)
        )
        for req_id in story.requirements
        if not any(_resolves(req_id, entry, text) for entry, text in registry)
    ]


def check_validation_present(story: LintStory) -> list[Violation]:
    """R10 — ``## Validation`` exists and is more than the template placeholder.

    One runnable (non-blank, non-``#``) line in a fenced block passes; with none, the
    section passes only on prose that is neither empty nor the template's placeholder.
    Whether a suite-invoking block states its floor stays R3's call.
    """
    section = _sections(story.content).get(_VALIDATION_HEADING)
    if section is not None:
        for block in _fenced_blocks(section):
            if any(
                line.strip() and not line.lstrip().startswith("#") for line in block.splitlines()
            ):
                return []
        prose: list[str] = []
        in_fence = False
        for line in section.splitlines():
            if _FENCE_RE.match(line):
                in_fence = not in_fence
            elif not in_fence and line.strip():
                prose.append(line.strip())
        if prose and prose != [_VALIDATION_PLACEHOLDER]:
            return []
    return [Violation(R10, story.display, _R10_REASON)]


def _collapse(text: str) -> str:
    return _WHITESPACE_RE.sub(" ", text).strip()


def _citation_units(content: str) -> list[str]:
    """The story body split into bullets and paragraphs, fences and audit blocks dropped.

    A unit ends at a blank line, a heading, a fence, or the start of another bullet — so a
    path is only ever paired with a citation it shares a bullet or paragraph with.
    """
    body = _FRONTMATTER_RE.sub("", content, count=1)
    units: list[str] = []
    current: list[str] = []
    in_fence = False
    excluded = False

    def flush() -> None:
        if current:
            units.append("\n".join(current))
            current.clear()

    for line in body.splitlines():
        if _FENCE_RE.match(line):
            flush()
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        heading = _SECTION_HEADING_RE.match(line)
        if heading:
            flush()
            excluded = heading.group("text") in _R11_EXCLUDED_HEADINGS
            continue
        if excluded:
            continue
        if not line.strip():
            flush()
            continue
        if _UNIT_BULLET_RE.match(line):
            flush()
        current.append(line)
    flush()
    return units


def _is_md_path(token: str) -> bool:
    return (
        token.endswith(".md") and len(token) > len(".md") and not any(c.isspace() for c in token)
    )


def _headings(text: str) -> frozenset[str]:
    """Every markdown heading's text, whitespace-collapsed; fenced lines are not headings."""
    found: set[str] = set()
    in_fence = False
    for line in text.splitlines():
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        heading = _SECTION_HEADING_RE.match(line)
        if heading:
            found.add(_collapse(heading.group("text")))
    return frozenset(found)


def check_cited_sections(story: LintStory, repo_root: Path) -> list[Violation]:
    """R11 — every ``§ "<text>"`` beside a backticked ``.md`` path names a real heading.

    The nearest preceding path in the same bullet or paragraph is the referent; with none
    the referent is ambiguous and the citation is skipped. Quoted text containing ``…`` or
    starting with ``<`` is a placeholder. Comparison is exact after collapsing whitespace.
    """
    violations: list[Violation] = []
    headings_by_path: dict[str, frozenset[str] | None] = {}
    seen: set[str] = set()
    for unit in _citation_units(story.content):
        paths = [
            (match.start(), match.group("path"))
            for match in _BACKTICKED_RE.finditer(unit)
            if _is_md_path(match.group("path"))
        ]
        for citation in _CITATION_RE.finditer(unit):
            text = _collapse(citation.group("text"))
            if not text or "…" in text or text.startswith("<"):
                continue
            preceding = [path for start, path in paths if start < citation.start()]
            if not preceding:
                continue
            cited = preceding[-1]
            if cited not in headings_by_path:
                headings_by_path[cited] = _read_headings(repo_root, cited)
            headings = headings_by_path[cited]
            if headings is None:
                reason = _R11_MISSING_FILE_REASON.format(path=cited)
            elif text in headings:
                continue
            else:
                reason = _R11_MISSING_HEADING_REASON.format(text=text, path=cited)
            if reason not in seen:
                seen.add(reason)
                violations.append(Violation(R11, story.display, reason))
    return violations


def _read_headings(repo_root: Path, relative: str) -> frozenset[str] | None:
    """Headings of *relative* under *repo_root*; None when the file cannot be read.

    A path that escapes the root, is absent, or will not decode reports as missing.
    """
    path = _contained_path(repo_root, relative)
    if path is None or not path.is_file():
        return None
    try:
        return _headings(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        logger.info("%s: cited file %s unreadable (%s)", R11, relative, exc)
        return None


def _top_level_names(source: str) -> frozenset[str]:
    """Names a module defines at top level: def, async def, class, assignment targets."""
    names: set[str] = set()
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                names.update(_target_names(target))
        elif isinstance(node, ast.AnnAssign):
            names.update(_target_names(node.target))
    return frozenset(names)


def _target_names(target: ast.expr) -> set[str]:
    if isinstance(target, ast.Name):
        return {target.id}
    if isinstance(target, (ast.Tuple, ast.List)):
        return {name for element in target.elts for name in _target_names(element)}
    return set()


def check_named_code(story: LintStory, repo_root: Path) -> list[Violation]:
    """R12 — a backticked ``module.name`` in an AC bullet is defined by that module.

    Only modules that exist under :data:`R12_PACKAGE_ROOT` are judged; a missing module,
    a file-extension name, a ``New `` prefix or a ``(new)`` Files entry is silent. A module
    that does not parse is not judged either — the false-red direction.
    """
    section = _sections(story.content).get(_AC_HEADING)
    if section is None:
        return []
    new_modules = {path for path, marked_new in files_bullets(story.content) if marked_new}
    names_by_module: dict[str, frozenset[str] | None] = {}
    violations: list[Violation] = []
    seen: set[str] = set()
    for bullet in logical_bullets(section):
        for token in _BACKTICKED_RE.finditer(bullet):
            named = _NAMED_CODE_RE.match(token.group("path"))
            if named is None:
                continue
            module, name = named.group("module"), named.group("name")
            if name in R12_FILE_EXTENSIONS:
                continue
            if _NEW_PREFIX_RE.search(bullet[: token.start()]):
                continue
            relative = (R12_PACKAGE_ROOT / f"{module}.py").as_posix()
            if relative in new_modules:
                continue
            if module not in names_by_module:
                names_by_module[module] = _read_module_names(repo_root, relative)
            defined = names_by_module[module]
            if defined is None or name in defined:
                continue
            reason = _R12_REASON.format(module=module, name=name, path=relative)
            if reason not in seen:
                seen.add(reason)
                violations.append(Violation(R12, story.display, reason))
    return violations


def _read_module_names(repo_root: Path, relative: str) -> frozenset[str] | None:
    path = _contained_path(repo_root, relative)
    if path is None or not path.is_file():
        return None
    try:
        return _top_level_names(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, SyntaxError, ValueError) as exc:
        logger.info("%s: module %s not judged (%s)", R12, relative, exc)
        return None


def _entrypoint(tokens: list[str]) -> str | None:
    """The R13 entrypoint a tokenized line invokes via ``-m``, or None."""
    for index, token in enumerate(tokens[:-1]):
        if token == "-m" and tokens[index + 1] in R13_ENTRYPOINT_FLAGS:
            return tokens[index + 1]
    return None


def _carries_flag(tokens: list[str], flag: str) -> bool:
    return any(token == flag or token.startswith(f"{flag}=") for token in tokens)


def check_validation_cli_flags(story: LintStory, repo_root: Path) -> list[Violation]:
    """R13 — a Validation line invoking an in-repo CLI carries the flags this repo needs.

    One violation per line, listing every owed flag in the mapping's fixed order. A flag
    present on the line, or whose default exists under *repo_root*, is not owed. A line
    ``shlex`` cannot tokenize is not judged — the false-red direction.
    """
    section = _sections(story.content).get(_VALIDATION_HEADING)
    if section is None:
        return []
    violations: list[Violation] = []
    for block in _fenced_blocks(section):
        for line in block.splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            try:
                tokens = shlex.split(line, comments=True)
            except ValueError:
                continue
            entrypoint = _entrypoint(tokens)
            if entrypoint is None:
                continue
            owed: list[str] = []
            for flag, default in R13_ENTRYPOINT_FLAGS[entrypoint]:
                if _carries_flag(tokens, flag):
                    continue
                if default is None:
                    owed.append(flag)
                elif not (repo_root / default).exists():
                    owed.append(_R13_DEFAULT_ABSENT.format(flag=flag, path=default.as_posix()))
            if owed:
                short = entrypoint.rsplit(".", 1)[-1]
                reason = _R13_REASON_PREFIX.format(entrypoint=short) + ", ".join(owed)
                violations.append(Violation(R13, story.display, reason))
    return violations


def _frontmatter_jira_key(path: Path) -> str | None:
    """The frontmatter ``jira_key`` of *path* when it is a real key; None otherwise."""
    try:
        match = _FRONTMATTER_RE.match(path.read_text(encoding="utf-8"))
        if match is None:
            return None
        meta = yaml.safe_load(match.group(0).split("\n", 1)[1].rsplit("---", 1)[0])
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        logger.info("%s: skipped by R14 — unreadable frontmatter (%s)", path, exc)
        return None
    if not isinstance(meta, dict):
        return None
    key = meta.get("jira_key")
    if not isinstance(key, str) or not _JIRA_KEY_RE.match(key):
        return None
    return key


def check_duplicate_jira_keys(stories_root: Path, display_root: Path) -> list[Violation]:
    """R14 — a ``jira_key`` carried by two or more files under *stories_root*.

    Its own discovery over every ``*.md`` in every tier — ``done/``, legacy directories and
    ``_``-prefixed files included — deliberately not :func:`active_story_files`. One
    violation per key, on the lexically first display path, so the count is stable.
    """
    paths_by_key: dict[str, list[str]] = {}
    for path in sorted(stories_root.rglob("*.md")):
        key = _frontmatter_jira_key(path)
        if key is not None:
            paths_by_key.setdefault(key, []).append(_display_path(path, display_root))
    violations: list[Violation] = []
    for key, paths in paths_by_key.items():
        if len(paths) < 2:
            continue
        first, *others = sorted(paths)
        violations.append(
            Violation(R14, first, _R14_REASON.format(key=key, others=", ".join(others)))
        )
    return violations


def check_managed_labels(story: LintStory) -> list[Violation]:
    """R15 — one violation per sync-managed or reserved-trigger label in ``labels:``."""
    managed = {name.lower() for name in (*SYNC_MANAGED_LABELS, RESERVED_TRIGGER_LABEL)}
    return [
        Violation(R15, story.display, _R15_REASON.format(label=label))
        for label in story.labels
        if label.lower() in managed or label.startswith("!")
    ]


def _undeclared_gherkin(ac: str, scenario_name: str | None) -> str | None:
    """Find a scenario or tag line not belonging to the declared scenario."""
    pending_tag: str | None = None
    for raw_line in ac.splitlines():
        line = raw_line.strip()
        if line.startswith(_AC_TAG_PREFIXES):
            pending_tag = pending_tag or line
        elif match := _AC_SCENARIO_RE.match(line):
            if match[1] != scenario_name:
                return pending_tag or line
            pending_tag = None
        elif line and not line.startswith(("#", "@")) and pending_tag:
            return pending_tag
    return pending_tag


def check_test_story(story: LintStory, test_folder: str) -> list[Violation]:
    locations = {
        path_is_within(path, test_folder) for path, _ in listed_file_bullets(story.content)
    }
    violations: list[Violation] = []
    if rule_applies(R16, story) and locations == {True, False}:
        violations.append(
            Violation(R16, story.display, f"## Files mixes paths inside and outside {test_folder}")
        )

    check_gherkin = rule_applies(R17, story) and True not in locations
    regression = story.regression_test
    check_regression = rule_applies(R18, story) and regression is not None
    if not (check_gherkin or check_regression):
        return violations
    ac = _sections(story.content).get(_AC_HEADING, "")
    if check_gherkin:
        scenario = regression.name if regression and regression.kind == "scenario" else None
        if marker := _undeclared_gherkin(ac, scenario):
            violations.append(
                Violation(
                    R17,
                    story.display,
                    f"## Acceptance criteria has Gherkin ({_snippet(marker)}) "
                    f"but ## Files has no path under {test_folder}",
                )
            )
    if check_regression and regression is not None:
        if not re.search(rf"(?<!\w){re.escape(_collapse(regression.name))}(?!\w)", _collapse(ac)):
            violations.append(
                Violation(
                    R18,
                    story.display,
                    f"regression_test name {regression.name!r} is not named "
                    "in Acceptance criteria",
                )
            )
    return violations


def _check_feature_tags(text: str, display: str, open_slugs: set[str]) -> list[Violation]:
    violations: list[Violation] = []
    tags: set[str] = set()
    docstring: str | None = None
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if docstring is not None:
            if line == docstring:
                docstring = None
            continue
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            tags.update(line.split())
            continue
        if line.startswith(('"""', "```")):
            docstring = line[:3]
        if match := _FEATURE_SCENARIO_RE.match(line):
            has_open_story = any(
                tag.startswith("@story:") and tag.removeprefix("@story:") in open_slugs
                for tag in tags
            )
            if "@blocked" in tags and not has_open_story:
                violations.append(
                    Violation(
                        R19,
                        display,
                        f"line {line_no}: scenario {match[1]!r} has @blocked "
                        "but no @story:<slug> resolving to an open story",
                    )
                )
        tags.clear()
    return violations


def check_blocked_feature_scenarios(
    folder: Path, repo_root: Path, stories: list[LintStory]
) -> list[Violation]:
    """R19 scans the feature tree once, even when no stories are open."""
    open_slugs = {story.slug for story in stories}
    violations: list[Violation] = []
    for path in sorted(folder.rglob("*.feature")):
        if not path.is_file() or not path.resolve().is_relative_to(folder):
            continue
        display = _display_path(path, repo_root)
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            violations.append(Violation(PARSE_RULE_ID, display, f"unreadable feature file: {exc}"))
            continue
        violations.extend(_check_feature_tags(text, display, open_slugs))
    return violations


def _read_registry_texts(
    entries: list[RegistryEntry], repo_root: Path
) -> list[tuple[RegistryEntry, str]]:
    texts: list[tuple[RegistryEntry, str]] = []
    for entry in entries:
        path = _contained_path(repo_root, entry.path)
        try:
            if path is None:
                raise OSError("path escapes the repo root")
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            logger.info("%s: registry file %s unreadable (%s)", R9, entry.path, exc)
            text = ""
        texts.append((entry, text))
    return texts


def lint_stories(stories_root: Path, repo_root: Path, *, draft: bool = False) -> list[Violation]:
    """Run every rule over the active story tiers and return the violations, sorted."""
    stories, violations = load_stories(stories_root, repo_root, draft=draft)
    violations.extend(check_file_overlap(stories, repo_root))
    violations.extend(check_never_synced_under_done_epic(stories_root, repo_root))
    violations.extend(check_duplicate_jira_keys(stories_root, repo_root))
    canceled = canceled_slugs(stories_root)
    bindings, test_config, bindings_errors = _read_lint_bindings(repo_root)
    violations.extend(bindings_errors)
    entries, registry_errors = _registry_from_bindings(bindings)
    violations.extend(registry_errors)
    registry = _read_registry_texts(entries, repo_root)
    if not entries and not registry_errors and (test_config is not None or bindings):
        logger.info(R9_UNCONFIGURED)
    if not (repo_root / R12_PACKAGE_ROOT).is_dir():
        logger.info(R12_INACTIVE)
    test_folder = None
    if test_config is not None:
        if test_config.mode == "off":
            logger.info(TEST_STORY_LINT_OFF)
        else:
            test_folder = test_config.test_folder
            assert test_folder is not None
            folder = _contained_path(repo_root, test_folder)
            if folder is None:
                violations.append(
                    Violation(
                        PARSE_RULE_ID,
                        BINDINGS_PATH.as_posix(),
                        "TEST_FOLDER must resolve to a directory inside the repository",
                    )
                )
                test_folder = None
            else:
                violations.extend(check_blocked_feature_scenarios(folder, repo_root, stories))
    for story in stories:
        if rule_applies(R2, story):
            violations.extend(check_replay_ac(story))
        if rule_applies(R3, story):
            violations.extend(check_validation_floor(story))
        if rule_applies(R4, story):
            violations.extend(check_ac_concreteness(story))
        if rule_applies(R5, story):
            violations.extend(check_external_sources(story))
        violations.extend(check_unstamped_never_synced(story))
        violations.extend(check_canceled_dependencies(story, canceled))
        if registry and rule_applies(R9, story):
            violations.extend(check_requirements_resolve(story, registry))
        if rule_applies(R10, story):
            violations.extend(check_validation_present(story))
        if rule_applies(R11, story):
            violations.extend(check_cited_sections(story, repo_root))
        if rule_applies(R12, story):
            violations.extend(check_named_code(story, repo_root))
        if rule_applies(R13, story):
            violations.extend(check_validation_cli_flags(story, repo_root))
        violations.extend(check_managed_labels(story))
        if test_folder is not None:
            violations.extend(check_test_story(story, test_folder))
    return sorted(violations, key=lambda item: (item.path, item.rule_id, item.reason))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Advisory story lint: report violations of the lintable format-spec authoring "
            "rules across the active story tiers."
        )
    )
    parser.add_argument(
        "--stories-root",
        default=DEFAULT_STORIES_DIR,
        help=f"Stories root to scan (default: {DEFAULT_STORIES_DIR}).",
    )
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root that story paths are reported and resolved against.",
    )
    parser.add_argument(
        "--draft",
        action="store_true",
        help="Allow template-derived story outlines in a draft pull request.",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    repo_root = Path(args.repo_root)
    stories_root = Path(args.stories_root)
    if not stories_root.is_absolute():
        stories_root = repo_root / stories_root
    if not stories_root.is_dir():
        print(f"{PARSE_RULE_ID}: {args.stories_root}: stories root not found")
        return 1

    violations = lint_stories(stories_root, repo_root, draft=args.draft)
    for violation in violations:
        print(violation.render())
    if violations:
        print(f"\n{len(violations)} story lint violation(s) — advisory.")
        return 1
    print("Story lint: no violations.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
