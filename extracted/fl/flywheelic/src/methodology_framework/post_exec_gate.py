"""Merge-time gate on default post-execution notes in closure PRs (METH-74).

The post-execution notes block is read by three consumers — retros, the
populator's settled/populated precondition (:mod:`methodology_framework.done_moves`)
and the router's not-yet-executed signal. A story that closes with the block at
template default misleads all three; this merge-time check catches the omission
where it happens — the PR that carries the story's implementation.

This module is the whole policy, as pure functions over (changed paths, their
contents):

* **Detection** — a story file's block is *default* when the fields inside the
  block following the **last** ``## Post-execution notes`` heading all still
  carry the story template's literal values. An explicit ``not_applicable``
  marker (the manual-gate escape, shared with ``done_moves.NOT_APPLICABLE``)
  counts as populated.
* **Firing rule** — a default block fails when the PR is the story's *closure*
  artifact, which it is in either of two shapes. The **PR-wide** shape: the PR
  also changes a **non-markdown** file outside the stories root. Markdown never
  carries a code story's change, so a markdown-only PR is the authoring/filing
  case whatever directories its files live in — the loop files new stories
  together with ``methodology/followups.md`` and a session-handoff doc, and
  those companions must not read as implementation. The ``manual-gate`` label
  plays **no part** in the rule: per the format spec it is a *hold* (the story
  waits in To Do for a human transition) and says nothing about which PR
  carries the execution — an earlier label leg treated every PR touching a held
  story as its closure and blocked the filing of held forward stories (first
  adopter false positive, 2026-08-19). The **per-file** shape: a markdown-only
  PR that *rewrites* the post-execution block of a story whose **base** version
  already carries a ``jira_key`` is a notes writeback, and a notes writeback is
  a closure — the router's cross-repo and feature-branch writeback PRs carry
  the audit record alone, by construction with no implementation file beside
  it. That shape needs the file's base content, so it is judged only when the
  caller supplies *read_base_content*; without it the module behaves exactly as
  the PR-wide rule alone. A filing (a story with ``jira_key: null``, or one
  absent from the base), the sync's key writeback (frontmatter only) and the
  populator's ACU writeback (block rewritten but populated) all stay green.

Only paths handed in are considered, so the ``done/`` tier and untouched stubs
elsewhere in the corpus are never read.

A second mode judges the *epic* instead of the changed files (METH-122). On a PR
whose head is ``fb/<slug>`` and whose base is the repository default branch --
the integration PR that closes a feature-branch epic -- the gate reads the epic
directory and passes only when every member story has finished its loop: a
populated post-execution block carrying an ``implementation_pr`` (or
``waived: true``), under a synced, FB-shaped marker, on a PR titled with the
epic key alone. Every other head/base combination runs the changed-file
evaluation above unchanged.

On a PR into a feature branch the caller may also hand the gate the story files'
content on the **default branch** (METH-166). A changed story file whose head
content equals that content -- compared after normalizing both sides to ``\n``
line endings and stripping each line's trailing whitespace, nothing else -- is
the default branch's state arriving on the FB (the routine default -> FB merge of
the bootstrap checklist's row 2.10), already authored and judged there. It is
skipped before any other judgement, logged, and listed in
``GateResult.default_branch_identical``. A story file that differs from the
default branch is judged exactly as before; the CLI supplies the reader only for
``fb/`` bases, so a PR into the default branch never consults it.

A gate check that reads the scoping block declares the router version that first
mandated what it checks, and exempts earlier blocks (METH-165): a scoping block
cannot be re-scoped after its session ends, so a check reading blocks written
before the rule existed can only fail them. The cohort is the *executor's*
version -- the block's ``playbook_version`` (``<id>@<semver>``, router step 11) --
and each exemption is logged. Today one check has a floor
(``AC_COVERAGE_ROUTER_FLOOR``); this becomes a table when a second needs one.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Callable, Iterable, Mapping, Sequence

import frontmatter
import yaml

from methodology_framework.done_moves import NOT_APPLICABLE
from methodology_framework.story_discovery import (
    EPIC_MARKER,
    discover_epics,
    epic_for_story,
    get_all_story_files,
    is_epic_marker,
)
from methodology_framework.story_model import (
    DEFAULT_STORIES_DIR,
    DONE_TIER,
    POST_EXEC_HEADING,
    ac_verification_entries,
    acceptance_criteria_bullets,
    jira_key_from_content,
    playbook_version_from_content,
)
from methodology_framework.story_model import (
    post_exec_block as _shared_post_exec_block,
)
from methodology_framework.story_parser import parse_epic_file

logger = logging.getLogger(__name__)

# POST_EXEC_HEADING is imported, not redefined: the heading text has exactly one
# home (``story_model``), shared with the sweep, the writeback and the fixtures.

_FENCE_RE = re.compile(r"```[a-zA-Z]*\n(?P<body>.*?)```", re.DOTALL)

# A feature branch is named after the one epic it carries (spec 1.6.0 §
# "Feature-branch epics"), so the head ref names the epic directory to read.
FB_HEAD_RE = re.compile(r"^fb/(?P<slug>[A-Za-z0-9._-]+)$")

# A whole-word Jira key in a PR title — the repo's shared key shape (a one-letter
# project prefix included), so the title names the story the PR implements.
_TITLE_KEY_RE = re.compile(r"\b[A-Z][A-Z0-9]*-[0-9]+\b")

DEFAULT_BRANCH = "main"

_WAIVED_RE = re.compile(r"^waived:\s*(?:true|True)\s*$", re.MULTILINE)

_FRONTMATTER_RE = re.compile(r"\A---\n(?P<body>.*?)\n---\s*?$", re.DOTALL | re.MULTILINE)

# The story template's literal post-execution-notes defaults
# (``methodology/templates/story.md`` and the packaged
# ``templates/stories/_template.md``). ``test_post_exec_gate`` re-derives these
# from the packaged template, so a template edit fails loudly instead of
# silently loosening the gate.
TEMPLATE_DEFAULTS: Mapping[str, object] = {
    "actual_hours": 0,
    "estimated_hours": 0,
    "estimate_delta_pct": 0,
    "ac_bullets_clarified": 0,
    "ac_clarifications": [],
    "drift_events": [],
    "rescoping_required": False,
    "rescoping_reason": "",
    "files_touched_outside_spec": [],
    "surprises": [],
    "recommended_runbook_updates": [],
    "regression_evidence": {"base_run": "", "passing_run": ""},
    "agent_session_url": "",
    "agent_acus": "pending",
    "implementation_pr": "",
}

# Story-library files that are not stories: the materialized story template
# (default block by definition) and directory readmes.
_NON_STORY_BASENAMES = frozenset({"_template.md", "README.md"})

# The agent-populated fields the ``not_applicable`` marker is read from, in both
# this gate and ``done_moves``' populated-precondition.
_AGENT_FIELDS = ("agent_acus", "agent_session_url")

_REMEDIATION = (
    f"Populate the `{POST_EXEC_HEADING}` block before merging a story's closure PR "
    "(actual_hours, surprises and the rest — the router playbook's post-exec-notes "
    'discipline, methodology/devin-story-format.md § "Feedback loop and post-execution '
    'notes"). When no agent session ran and the values are genuinely inapplicable, write an '
    f"explicit `{NOT_APPLICABLE}` marker with a one-line reason instead."
)

_FB_REMEDIATION = (
    "A feature-branch epic closes only when every member story has finished its loop: "
    "finish or waive (`waived: true`) the stories named above, and title this PR with the "
    "epic key alone so the epic-close automation fires on it "
    '(methodology/devin-story-format.md § "Feature-branch epics").'
)

_TARGET_REMEDIATION = (
    "A PR into fb/<slug> implements a story under epic <slug>, and an FB-shaped epic's "
    "story is implemented only against fb/<slug>. "
    "Retarget the PR to the story's derived target: fb/<slug> for a story under an "
    "FB-shaped epic <slug>, the default branch otherwise (docs/filing-shapes.md case 3; "
    'methodology/devin-story-format.md § "Feature-branch epics").'
)

_AC_COVERAGE_REMEDIATION = (
    "Give the story's scoping block one `ac_verification_approach` entry per acceptance-"
    "criteria bullet, each beginning `AC <n>:` (router step 11; "
    'methodology/devin-story-format.md § "Pre- and post-execution discipline").'
)

# GateFinding kinds: a default post-execution block, a PR base that is not the
# story's derived target, or a closing story whose scoping block does not map every
# acceptance criterion. The kind picks the failure text's remediation.
POST_EXEC_FINDING = "post_exec"
BASE_TARGET_FINDING = "base_target"
AC_COVERAGE_FINDING = "ac_coverage"


# ---------------------------------------------------------------------------
# Anchored block reads
# ---------------------------------------------------------------------------


def post_exec_block(content: str) -> str | None:
    """Return the fenced YAML body of the post-execution notes block.

    The block's bounds come from
    :func:`methodology_framework.story_model.post_exec_block`, the single owner of
    "which text is the post-execution block"; this consumer narrows the slice to
    its fenced YAML body when it carries one. Returns None when the file has no
    post-execution-notes heading at all -- the gate then cannot judge the file,
    which passes it (see :func:`is_default_post_exec_block`).
    """
    section = _shared_post_exec_block(content)
    if section is None:
        return None
    fence = _FENCE_RE.search(section)
    return fence.group("body") if fence else section


def post_exec_fields(content: str) -> dict[str, object] | None:
    """Parse the anchored post-exec block into a mapping of fields.

    Returns None when the file carries no block, or when the block does not parse
    as a YAML mapping — an unparseable block is a story-format problem, not a
    default block, and this gate does not judge it.
    """
    block = post_exec_block(content)
    if block is None:
        return None
    try:
        parsed = yaml.safe_load(block)
    except yaml.YAMLError:
        return None
    if not isinstance(parsed, dict):
        return None
    return {str(key): value for key, value in parsed.items()}


def marks_not_applicable(fields: Mapping[str, object]) -> bool:
    """True when an **agent-populated field** carries the ``not_applicable`` escape.

    The marker counts on ``agent_acus`` / ``agent_session_url`` only, which is the
    convention ``methodology/devin-story-format.md`` documents and the semantics
    :func:`methodology_framework.done_moves.post_exec_populated` reads. A bare
    ``not_applicable:`` key of its own used to satisfy this gate while leaving the
    sweep's precondition unmet, so the story passed merge and then squatted
    unretired in the active tier; the code now aligns to the docs.
    """
    for key in _AGENT_FIELDS:
        value = fields.get(key)
        if isinstance(value, str) and NOT_APPLICABLE in value.lower():
            return True
    return False


def _is_blank(value: object) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _is_default_value(key: str, value: object) -> bool:
    default = TEMPLATE_DEFAULTS[key]
    if isinstance(default, dict):
        return isinstance(value, dict) and all(
            field in default and _is_blank(entry) for field, entry in value.items()
        )
    if isinstance(default, bool) or isinstance(value, bool):
        return bool(value) == bool(default)
    if isinstance(default, (int, float)) and isinstance(value, (int, float)):
        return float(value) == float(default)
    if isinstance(default, list):
        return not value if value is None else value == default
    if default == "":
        return _is_blank(value)
    if isinstance(default, str) and isinstance(value, str):
        return value.strip().lower() == default.strip().lower()
    return value == default


def is_default_post_exec_block(content: str) -> bool:
    """True when the anchored block still carries the template's literal values.

    A field absent from the block counts as its default (the template ships every
    key, so an omission is not content); any value that differs, any extra field,
    and any ``not_applicable`` marker make the block populated.
    """
    fields = post_exec_fields(content)
    if fields is None:
        return False
    if marks_not_applicable(fields):
        return False
    for key, value in fields.items():
        if NOT_APPLICABLE in key.lower():
            # A bare marker key is not content: it claims the agent fields are
            # inapplicable without saying so on them, which is exactly the shape
            # ``marks_not_applicable`` above no longer honors. Skipping it here
            # keeps the extra-field rule from re-admitting it as "populated".
            continue
        if key not in TEMPLATE_DEFAULTS:
            return False
        if not _is_default_value(key, value):
            return False
    return True


def is_waived(content: str) -> bool:
    """True when the story's frontmatter carries ``waived: true``.

    A waived story is deliberately not executed, so the FB closure gate accepts
    it without notes — the same escape ``StoryMeta.waived`` carries for the sync.

    Only the leading frontmatter block is read: story bodies quote example YAML
    in fenced blocks, and a quoted ``waived: true`` must not waive the story.
    """
    match = _FRONTMATTER_RE.match(content)
    if match is None:
        return False
    return _WAIVED_RE.search(match.group("body")) is not None


# ---------------------------------------------------------------------------
# Changed-file classification
# ---------------------------------------------------------------------------


def _normalize(rel_path: str) -> str:
    # Strips './' prefixes only — a character-wise strip would eat the leading dot
    # of dotted roots like '.github/workflows/ci.yml'.
    path = rel_path.strip()
    while path.startswith("./"):
        path = path[2:]
    return PurePosixPath(path).as_posix()


def _stories_prefix(stories_dir: str) -> str:
    return _normalize(stories_dir).rstrip("/") + "/"


def is_story_file(rel_path: str, stories_dir: str = DEFAULT_STORIES_DIR) -> bool:
    """True when *rel_path* is an active-tier story markdown file.

    ``done/``-tier files are excluded: the done tier is closure history, and a
    populator retire-move must never be judged as a closure PR.
    """
    normalized = _normalize(rel_path)
    prefix = _stories_prefix(stories_dir)
    if not normalized.startswith(prefix) or not normalized.endswith(".md"):
        return False
    parts = PurePosixPath(normalized[len(prefix) :]).parts
    if parts and parts[0] == DONE_TIER:
        return False
    return PurePosixPath(normalized).name not in _NON_STORY_BASENAMES


def changes_outside_stories(
    changed_paths: Iterable[str], stories_dir: str = DEFAULT_STORIES_DIR
) -> tuple[str, ...]:
    """Return the changed non-markdown paths that live outside the stories root.

    A non-empty result makes the PR implementation-shaped: it carries the change
    the story describes, so merging it closes the story. Markdown is exempt —
    documentation never carries a code story's implementation, so a markdown-only
    PR stays authoring-shaped regardless of where the markdown lives.
    """
    prefix = _stories_prefix(stories_dir)
    normalized = {_normalize(path) for path in changed_paths}
    return tuple(
        sorted(
            path
            for path in normalized
            if not path.startswith(prefix) and not path.lower().endswith(".md")
        )
    )


# ---------------------------------------------------------------------------
# The gate
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GateFinding:
    """One story file whose default block fails the gate, and why."""

    path: str
    reason: str
    kind: str = POST_EXEC_FINDING


@dataclass(frozen=True)
class GateResult:
    """Outcome of evaluating one PR's changed files against the gate."""

    findings: tuple[GateFinding, ...]
    evaluated: tuple[str, ...]
    closure_shaped: bool
    outside_paths: tuple[str, ...]
    # Keys of the stories this PR closes as a notes writeback, in path order.
    writeback_keys: tuple[str, ...] = ()
    # Set in feature-branch closure mode: the epic this PR integrates, and its
    # Jira key once the marker is synced.
    fb_slug: str | None = None
    fb_key: str | None = None
    # Changed story files skipped because their content equals the default
    # branch's: the default branch arriving on a feature branch, not judged.
    default_branch_identical: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.findings

    @property
    def feature_branch_mode(self) -> bool:
        return self.fb_slug is not None

    def format_summary(self) -> str:
        """One-line summary of a passing run."""
        if self.fb_slug is not None:
            return (
                "Post-execution notes gate (feature-branch closure): epic "
                f"{self.fb_slug} ({self.fb_key}), {len(self.evaluated)} member story "
                "file(s) checked, all closed."
            )
        skipped = (
            f" ({len(self.default_branch_identical)} identical to the default branch, not judged)"
            if self.default_branch_identical
            else ""
        )
        if not self.evaluated:
            return f"Post-execution notes gate: no changed story files to check{skipped}."
        if self.outside_paths:
            shape = (
                f"closure-shaped PR ({len(self.outside_paths)} changed non-markdown file(s) "
                "outside the stories root)"
            )
        elif self.writeback_keys:
            shape = (
                "closure-shaped PR (notes writeback on keyed story "
                f"{', '.join(self.writeback_keys)})"
            )
        else:
            shape = "markdown-only PR (story authoring/filing shape)"
        return (
            f"Post-execution notes gate: {len(self.evaluated)} changed story file(s) checked, "
            f"{shape} — no default blocks in closure position{skipped}."
        )

    def format_failure(self) -> str:
        """Multi-line failure naming every offending file and the remediation."""
        if self.fb_slug is not None:
            lines = [
                "Post-execution notes gate (feature-branch closure) failed for epic "
                f"{self.fb_slug} with {len(self.findings)} finding(s):"
            ]
        elif all(finding.kind == POST_EXEC_FINDING for finding in self.findings):
            lines = [
                f"Post-execution notes gate failed for {len(self.findings)} story file(s) "
                "merging with the unmodified template block:"
            ]
        else:
            lines = [f"Post-execution notes gate failed with {len(self.findings)} finding(s):"]
        for finding in self.findings:
            lines.append(f"  {finding.path} — {finding.reason}")
        lines.append("")
        if self.fb_slug is not None:
            lines.append(_FB_REMEDIATION)
        else:
            kinds = {finding.kind for finding in self.findings}
            if POST_EXEC_FINDING in kinds:
                lines.append(_REMEDIATION)
            if BASE_TARGET_FINDING in kinds:
                lines.append(_TARGET_REMEDIATION)
            if AC_COVERAGE_FINDING in kinds:
                lines.append(_AC_COVERAGE_REMEDIATION)
        return "\n".join(lines)


def notes_writeback_key(base_content: str | None, head_content: str) -> str | None:
    """Return the story's key when this change is a notes writeback, else None.

    A notes writeback rewrites the post-execution block of a story that already
    carried a ``jira_key`` on the PR's base: the key says the story is filed and
    synced (so this is not its filing), and the changed block says this PR is the
    one recording its execution. A story absent from the base, or whose base
    frontmatter has no key, is being filed; a block identical to the base's is
    some other edit (the sync's key writeback, a scope edit) and not a closure.
    """
    if base_content is None:
        return None
    key = jira_key_from_content(base_content)
    if key is None:
        return None
    if post_exec_block(base_content) == post_exec_block(head_content):
        return None
    return key


def _references_ac(entry: str, number: int) -> bool:
    return bool(
        re.match(rf"\s*AC\s*-?\s*{number}\b", entry, re.IGNORECASE)
        or re.match(rf"\s*{number}[.):]", entry)
    )


# The router version whose step 11 first mandated one ``ac_verification_approach``
# entry per AC bullet; scoping blocks stamped earlier (or unstamped) are exempt.
AC_COVERAGE_ROUTER_FLOOR = "1.15.0"


def _router_version(playbook_version: str) -> tuple[int, ...] | None:
    """Parse ``<id>@<semver>`` into comparable integers, or None if not dotted ints.

    A deliberate copy of ``check_story_lint._parse_spec_version``'s shape, kept here
    so the gate does not import the lint (METH-165).
    """
    parts = playbook_version.rpartition("@")[2].strip().lstrip("v").split(".")
    if not parts or not all(part.isdigit() for part in parts):
        return None
    return tuple(int(part) for part in parts)


def _ac_coverage_exempt(path: str, content: str) -> bool:
    """True (and logged) when the scoping block predates the router floor."""
    playbook_version = playbook_version_from_content(content)
    version = None if playbook_version is None else _router_version(playbook_version)
    floor = _router_version(AC_COVERAGE_ROUTER_FLOOR)
    assert floor is not None  # a literal
    if version is not None and version >= floor:
        return False
    logger.info(
        "%s: ac coverage exempt — scoped under %s (floor %s)",
        path,
        playbook_version if playbook_version is not None else "no playbook_version",
        AC_COVERAGE_ROUTER_FLOOR,
    )
    return True


def evaluate_ac_verification_coverage(path: str, content: str) -> list[GateFinding]:
    """Findings for a closing story whose scoping block does not map every AC bullet.

    With N acceptance-criteria bullets, the scoping block's ``ac_verification_approach``
    must carry at least N entries and reference every number 1..N (``AC <n>`` or
    ``<n>.``/``<n>)``/``<n>:`` at the entry's start). A short or unreadable list is one
    finding; otherwise each unreferenced number is one. A block scoped under a router
    older than ``AC_COVERAGE_ROUTER_FLOOR`` (or with no readable ``playbook_version``)
    is exempt and logged. The caller decides which files are closing -- this function
    judges whatever it is handed.
    """
    if _ac_coverage_exempt(path, content):
        return []
    bullets = acceptance_criteria_bullets(content)
    if not bullets:
        return [
            GateFinding(
                path=path,
                reason="no acceptance criteria bullets found",
                kind=AC_COVERAGE_FINDING,
            )
        ]
    entries = ac_verification_entries(content)
    count = len(bullets)
    if entries is None or len(entries) < count:
        mapped = 0 if entries is None else len(entries)
        return [
            GateFinding(
                path=path,
                reason=(
                    f"scoping block maps {mapped} of {count} acceptance criteria — "
                    "ac_verification_approach needs one entry per AC (router step 11)"
                ),
                kind=AC_COVERAGE_FINDING,
            )
        ]
    return [
        GateFinding(
            path=path,
            reason=f"AC {number} has no verification entry in the scoping block",
            kind=AC_COVERAGE_FINDING,
        )
        for number in range(1, count + 1)
        if not any(_references_ac(entry, number) for entry in entries)
    ]


def _normalize_content(content: str) -> str:
    """``\n`` line endings, each line's trailing whitespace stripped, then the whole's."""
    lines = content.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "\n".join(line.rstrip() for line in lines).rstrip()


def matches_default_branch(content: str, default_content: str | None) -> bool:
    """True when *content* equals the default branch's copy, up to line endings
    and trailing whitespace. A file absent from the default branch never matches."""
    if default_content is None:
        return False
    return _normalize_content(content) == _normalize_content(default_content)


def evaluate_post_exec_gate(
    changed_paths: Sequence[str],
    read_content: Callable[[str], str | None],
    *,
    stories_dir: str = DEFAULT_STORIES_DIR,
    read_base_content: Callable[[str], str | None] | None = None,
    read_default_branch_content: Callable[[str], str | None] | None = None,
) -> GateResult:
    """Evaluate the gate over one PR's changed files.

    *read_content* returns a changed story file's content, or None when it is
    unreadable (a deletion or a retire-move's old path) — unreadable files are
    skipped, so a story retiring to ``done/`` never fails the gate.

    *read_base_content* returns the same file's content on the PR's base, or None
    when the file is new there. Supplying it enables the per-file notes-writeback
    closure shape; omitting it leaves the PR-wide shape as the only firing rule.

    *read_default_branch_content* returns the file's content on the default
    branch, or None when it is absent there. Supplying it (the CLI does so only
    for PRs into ``fb/<slug>``) skips every changed story file whose content
    equals the default branch's before any other judgement.
    """
    outside = changes_outside_stories(changed_paths, stories_dir)
    story_paths = tuple(
        sorted({_normalize(p) for p in changed_paths if is_story_file(p, stories_dir)})
    )
    findings: list[GateFinding] = []
    evaluated: list[str] = []
    writeback_keys: list[str] = []
    identical: list[str] = []
    for path in story_paths:
        content = read_content(path)
        if content is None:
            continue
        if read_default_branch_content is not None and matches_default_branch(
            content, read_default_branch_content(path)
        ):
            logger.info(
                "%s: identical to the default branch — default-branch content arriving "
                "on the FB, not judged",
                path,
            )
            identical.append(path)
            continue
        evaluated.append(path)
        writeback_key = (
            notes_writeback_key(read_base_content(path), content)
            if read_base_content is not None
            else None
        )
        if writeback_key is not None:
            writeback_keys.append(writeback_key)
        if not is_default_post_exec_block(content):
            # Only the PR that closes the story (or writes its notes back) is judged:
            # a later markdown-only touch of an already-closed story is not its closure.
            fields = post_exec_fields(content)
            closing = bool(outside) or writeback_key is not None
            if closing and fields is not None and not marks_not_applicable(fields):
                findings.extend(evaluate_ac_verification_coverage(path, content))
            continue
        if outside:
            findings.append(
                GateFinding(
                    path=path,
                    reason=(
                        "default template block in an implementation-shaped PR — "
                        f"{len(outside)} changed non-markdown file(s) outside "
                        f"{_stories_prefix(stories_dir)} (e.g. {outside[0]})"
                    ),
                )
            )
            continue
        if writeback_key is not None:
            findings.append(
                GateFinding(
                    path=path,
                    reason=(
                        "post-execution block rewritten on a keyed story "
                        f"({writeback_key}) but left at the template default — "
                        "a notes writeback is a closure, not a filing"
                    ),
                )
            )
            continue
        # Markdown-only PR that is not a notes writeback: authoring/filing shape.
        # This includes filing a held (`manual-gate`-labeled) forward story — the
        # label is a hold, not a closure promise, and keying a firing leg on it
        # blocked the documented hold workflow (2026-08-19 false positive).
    return GateResult(
        findings=tuple(findings),
        evaluated=tuple(evaluated),
        closure_shaped=bool(outside) or bool(writeback_keys),
        outside_paths=outside,
        writeback_keys=tuple(writeback_keys),
        default_branch_identical=tuple(identical),
    )


# ---------------------------------------------------------------------------
# Feature-branch closure mode
# ---------------------------------------------------------------------------


def _branch_name(ref: str) -> str:
    """The bare branch name of a ref: ``origin/main`` and ``refs/heads/main`` -> ``main``.

    The workflow hands the gate the same ``origin/$BASE_REF`` it hands ``git
    show``, so the comparison against the default-branch *name* normalizes both
    sides rather than asking CI to pass the branch twice in two spellings.
    """
    name = ref.strip()
    for prefix in ("refs/heads/", "refs/remotes/", "origin/"):
        if name.startswith(prefix):
            name = name[len(prefix) :]
    return name


def feature_branch_slug(
    head_ref: str, base_ref: str, default_branch: str = DEFAULT_BRANCH
) -> str | None:
    """Return the epic slug when this PR is a feature-branch closure, else None.

    Both halves are required: an ``fb/<slug>`` head merging somewhere other than
    the default branch is an ordinary story PR into the feature branch's own
    lineage, and a non-``fb/`` head into the default branch is an ordinary PR.
    """
    match = FB_HEAD_RE.match(_branch_name(head_ref))
    if match is None:
        return None
    slug = match.group("slug")
    if slug.strip(".") == "":
        return None
    if _branch_name(base_ref) != _branch_name(default_branch):
        return None
    return slug


def _member_story_files(epic_dir: Path) -> list[Path]:
    """The epic's member story files, recursively, in path order.

    Enumeration follows story discovery (markers, readmes and sidecars are never
    stories), then drops the materialized template and ``_``-prefixed canceled
    stories — neither is a story the epic waits on.
    """
    return [
        path
        for path in get_all_story_files(epic_dir)
        if path.name not in _NON_STORY_BASENAMES and not path.name.startswith("_")
    ]


def _epic_markers(epic_dir: Path) -> list[Path]:
    return sorted(path for path in epic_dir.iterdir() if path.is_file() and is_epic_marker(path))


def _member_findings(rel_path: str, content: str, key: str) -> list[GateFinding]:
    if is_waived(content):
        return []
    findings: list[GateFinding] = []
    if is_default_post_exec_block(content):
        findings.append(
            GateFinding(
                path=rel_path,
                reason=(
                    "member story of a closing feature-branch epic still carries the "
                    "template post-execution block — the epic cannot close until this "
                    "story has run (or carries `waived: true`)"
                ),
            )
        )
    fields = post_exec_fields(content) or {}
    implementation_pr = fields.get("implementation_pr")
    if not (isinstance(implementation_pr, str) and implementation_pr.strip()):
        findings.append(
            GateFinding(
                path=rel_path,
                reason=(
                    "member story of a closing feature-branch epic has no "
                    f"`implementation_pr` — {key} needs every member's PR named (or "
                    "`waived: true`)"
                ),
            )
        )
    return findings


def evaluate_feature_branch_closure(
    slug: str,
    pr_title: str,
    *,
    stories_root: Path,
) -> GateResult:
    """Evaluate the closure of feature-branch epic *slug* for its integration PR.

    The epic directory is the unit of judgment, so this reads the corpus rather
    than the PR's diff: the FB carries the members' merged story PRs, and what
    the integration needs is proof that every one of them finished.
    """
    epic_dir = stories_root / slug
    markers = _epic_markers(epic_dir) if epic_dir.is_dir() else []
    if not markers:
        return GateResult(
            findings=(
                GateFinding(
                    path=_normalize(str(epic_dir)),
                    reason=(
                        f"head branch fb/{slug} names an epic that does not exist — no "
                        "epic directory with a marker (epic.md or <KEY>.md) under the "
                        "stories root"
                    ),
                ),
            ),
            evaluated=(),
            closure_shaped=True,
            outside_paths=(),
            fb_slug=slug,
        )
    if len(markers) > 1:
        return GateResult(
            findings=(
                GateFinding(
                    path=_normalize(str(epic_dir)),
                    reason=(
                        "epic directory carries two epic markers "
                        f"({', '.join(marker.name for marker in markers)}) — keep exactly "
                        "one (the keyed marker for a synced epic, epic.md otherwise)"
                    ),
                ),
            ),
            evaluated=(),
            closure_shaped=True,
            outside_paths=(),
            fb_slug=slug,
        )
    marker = markers[0]
    epic = parse_epic_file(marker, stories_root)
    marker_rel = _normalize(str(marker))
    if not epic.feature_branch:
        return GateResult(
            findings=(
                GateFinding(
                    path=marker_rel,
                    reason=(
                        "epic is not feature-branch-shaped — the marker has no "
                        f"`feature_branch: true`, so fb/{slug} is not its integration "
                        "branch"
                    ),
                ),
            ),
            evaluated=(),
            closure_shaped=True,
            outside_paths=(),
            fb_slug=slug,
        )
    if marker.name == EPIC_MARKER:
        return GateResult(
            findings=(
                GateFinding(
                    path=marker_rel,
                    reason=(
                        "epic has never been synced — no Jira key to close (the marker "
                        "is still epic.md, not <KEY>.md)"
                    ),
                ),
            ),
            evaluated=(),
            closure_shaped=True,
            outside_paths=(),
            fb_slug=slug,
        )
    key = marker.stem
    findings: list[GateFinding] = []
    evaluated: list[str] = []
    for member in _member_story_files(epic_dir):
        try:
            content = member.read_text(encoding="utf-8")
        except OSError:
            continue
        evaluated.append(_normalize(str(member)))
        findings.extend(_member_findings(_normalize(str(member)), content, key))
    if pr_title.strip() != key:
        findings.append(
            GateFinding(
                path=marker_rel,
                reason=(
                    "FB→default-branch PR title must be the epic key alone "
                    f"(`{key}`) so the epic-close automation fires on it and nothing "
                    f"else does — this PR is titled {pr_title.strip()!r}"
                ),
            )
        )
    return GateResult(
        findings=tuple(findings),
        evaluated=tuple(evaluated),
        closure_shaped=True,
        outside_paths=(),
        fb_slug=slug,
        fb_key=key,
    )


# ---------------------------------------------------------------------------
# PR base against the story's derived target
# ---------------------------------------------------------------------------


def story_key_from_title(pr_title: str) -> str | None:
    """The first whole-word Jira key in *pr_title*, or None."""
    match = _TITLE_KEY_RE.search(pr_title)
    return match.group(0) if match else None


def _frontmatter_key(path: Path) -> str | None:
    try:
        metadata = frontmatter.load(str(path)).metadata
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return None
    key = metadata.get("jira_key")
    return key.strip() if isinstance(key, str) else None


def active_story_by_key(stories_root: Path, key: str) -> Path | None:
    """The active story file (outside ``done/``) whose frontmatter ``jira_key`` is *key*.

    The key is read from frontmatter only — a story body may cite other keys.
    """
    if not stories_root.is_dir():
        return None
    done_root = stories_root / DONE_TIER
    for path in get_all_story_files(stories_root):
        if path.is_relative_to(done_root):
            continue
        if path.name in _NON_STORY_BASENAMES or path.name.startswith("_"):
            continue
        if _frontmatter_key(path) == key:
            return path
    return None


def evaluate_pr_base_against_story_target(
    pr_title: str,
    base_ref: str,
    default_branch: str,
    *,
    stories_root: Path,
) -> GateResult:
    """Fail a PR whose base is not the derived target of the story its title names.

    The rule is docs/filing-shapes.md case 3: a PR into ``fb/<slug>`` implements a
    story under FB-shaped epic ``<slug>``, and such a story is implemented only
    against ``fb/<slug>``. The target is derived exactly as the router derives it —
    the nearest enclosing epic marker's ``feature_branch`` flag, the default branch
    for a flat story or a non-FB epic. A title with no key, or a key no active
    story carries, is not judged here (a PR with no story is case 12).
    """
    passing = GateResult(findings=(), evaluated=(), closure_shaped=False, outside_paths=())
    key = story_key_from_title(pr_title)
    if key is None:
        return passing
    story_path = active_story_by_key(stories_root, key)
    if story_path is None:
        return passing
    story_rel = _normalize(str(story_path))
    try:
        epic = epic_for_story(story_path, discover_epics(stories_root))
    except ValueError as exc:
        return GateResult(
            findings=(
                GateFinding(
                    path=story_rel,
                    reason=f"cannot derive the story's target branch: {exc}",
                    kind=BASE_TARGET_FINDING,
                ),
            ),
            evaluated=(story_rel,),
            closure_shaped=True,
            outside_paths=(),
        )
    target = (epic.target_branch if epic is not None else None) or _branch_name(default_branch)
    base = _branch_name(base_ref)
    if base == target:
        return GateResult(
            findings=(), evaluated=(story_rel,), closure_shaped=False, outside_paths=()
        )
    return GateResult(
        findings=(
            GateFinding(
                path=story_rel,
                reason=(
                    f"PR base '{base}' does not match the story's target '{target}' "
                    "(docs/filing-shapes.md case 3)"
                ),
                kind=BASE_TARGET_FINDING,
            ),
        ),
        evaluated=(story_rel,),
        closure_shaped=True,
        outside_paths=(),
    )
