"""Flywheel skeleton inventory and manifest model.

Defines the canonical set of files that Flywheel's materialization action
creates in a target repo, and a manifest schema that records what was
materialized.  Also provides reusable validation functions for the skeleton
checker CLI.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from fnmatch import fnmatch
from pathlib import Path, PurePosixPath

import yaml

from methodology_framework.build_playbook import BindingConfigError, extract_bindings
from methodology_framework.router_skill import skill_paths

logger = logging.getLogger(__name__)

MANIFEST_PATH = ".flywheel/skeleton-manifest.json"
STORY_PR_SUITE_PATH = ".github/workflows/story-pr-test-suite.yml"
STORY_PR_SUITE_TEMPLATE = ("templates", "github_workflows", "consumer", "story-pr-test-suite.yml")

SKELETON_INVENTORY: tuple[str, ...] = (
    ".flywheel/version",
    ".flywheel/playbook-bindings.yml",
    ".flywheel/session-contract.md",
    ".github/workflows/flywheel-build-and-register.yml",
    ".github/workflows/flywheel-classify-docs-only.yml",
    ".github/workflows/flywheel-populate-story-acus.yml",
    ".github/workflows/flywheel-story-lint.yml",
    ".github/workflows/flywheel-story-post-exec-gate.yml",
    ".github/workflows/flywheel-test-folder-pr-check.yml",
    ".github/workflows/flywheel-test-story-evidence-gate.yml",
    ".github/workflows/flywheel-sync.yml",
    ".github/workflows/flywheel-version-guard.yml",
    ".github/workflows/flywheel-jira-close-on-merge.yml",
    ".github/workflows/flywheel-writeback-merge.yml",
    ".github/workflows/sync-stories-to-jira.yml",
    ".github/workflows/populate-story-acus.yml",
    ".github/workflows/story-lint.yml",
    ".github/workflows/story-post-exec-gate.yml",
    ".github/workflows/test-folder-pr-check.yml",
    ".github/workflows/test-story-evidence-gate.yml",
    STORY_PR_SUITE_PATH,
    ".github/workflows/flywheel-materialize.yml",
    ".github/workflows/claude-review.yml",
    ".github/workflows/jira-close-on-merge.yml",
    ".github/workflows/writeback-merge.yml",
    ".claude/skills/flywheel-pr-review/SKILL.md",
    ".claude/skills/flywheel-story-author/SKILL.md",
    ".agents/skills/flywheel-story-set-author/SKILL.md",
    ".agents/skills/flywheel-story-set-author/references/bot-instructions.md",
    ".claude/settings.json",
    ".claude/hooks/session-guard.mjs",
    "methodology/playbooks/router-base.body.md",
    "docs/stories/_template.md",
    "methodology/templates/execution-recipe.template.md",
    ".gitattributes",
    "docs/flywheel/Flywheel_Onboarding.pptx",
)

# Source-to-destination mapping: package resource paths → target repo paths.
# Entries with ``None`` as source are generated at materialization time.
TEMPLATE_MAP: tuple[tuple[tuple[str, ...] | None, str], ...] = (
    # Wrapper workflows (stamped with flywheel-version)
    (
        ("templates", "github_workflows", "wrappers", "flywheel-build-and-register.yml"),
        ".github/workflows/flywheel-build-and-register.yml",
    ),
    (
        ("templates", "github_workflows", "wrappers", "flywheel-classify-docs-only.yml"),
        ".github/workflows/flywheel-classify-docs-only.yml",
    ),
    (
        ("templates", "github_workflows", "wrappers", "flywheel-populate-story-acus.yml"),
        ".github/workflows/flywheel-populate-story-acus.yml",
    ),
    (
        ("templates", "github_workflows", "wrappers", "flywheel-story-lint.yml"),
        ".github/workflows/flywheel-story-lint.yml",
    ),
    (
        ("templates", "github_workflows", "wrappers", "flywheel-story-post-exec-gate.yml"),
        ".github/workflows/flywheel-story-post-exec-gate.yml",
    ),
    (
        ("templates", "github_workflows", "wrappers", "flywheel-test-folder-pr-check.yml"),
        ".github/workflows/flywheel-test-folder-pr-check.yml",
    ),
    (
        ("templates", "github_workflows", "wrappers", "flywheel-test-story-evidence-gate.yml"),
        ".github/workflows/flywheel-test-story-evidence-gate.yml",
    ),
    (
        ("templates", "github_workflows", "wrappers", "flywheel-sync.yml"),
        ".github/workflows/flywheel-sync.yml",
    ),
    (
        ("templates", "github_workflows", "wrappers", "flywheel-version-guard.yml"),
        ".github/workflows/flywheel-version-guard.yml",
    ),
    (
        ("templates", "github_workflows", "wrappers", "flywheel-jira-close-on-merge.yml"),
        ".github/workflows/flywheel-jira-close-on-merge.yml",
    ),
    (
        ("templates", "github_workflows", "wrappers", "flywheel-writeback-merge.yml"),
        ".github/workflows/flywheel-writeback-merge.yml",
    ),
    # Consumer workflows (plain copy)
    (
        ("templates", "github_workflows", "consumer", "sync-stories-to-jira.yml"),
        ".github/workflows/sync-stories-to-jira.yml",
    ),
    (
        ("templates", "github_workflows", "consumer", "populate-story-acus.yml"),
        ".github/workflows/populate-story-acus.yml",
    ),
    (
        ("templates", "github_workflows", "consumer", "story-lint.yml"),
        ".github/workflows/story-lint.yml",
    ),
    (
        ("templates", "github_workflows", "consumer", "story-post-exec-gate.yml"),
        ".github/workflows/story-post-exec-gate.yml",
    ),
    (
        ("templates", "github_workflows", "consumer", "test-folder-pr-check.yml"),
        ".github/workflows/test-folder-pr-check.yml",
    ),
    (
        ("templates", "github_workflows", "consumer", "test-story-evidence-gate.yml"),
        ".github/workflows/test-story-evidence-gate.yml",
    ),
    (STORY_PR_SUITE_TEMPLATE, STORY_PR_SUITE_PATH),
    (
        ("templates", "github_workflows", "consumer", "flywheel-materialize.yml"),
        ".github/workflows/flywheel-materialize.yml",
    ),
    (
        ("templates", "github_workflows", "consumer", "claude-review.yml"),
        ".github/workflows/claude-review.yml",
    ),
    (
        ("templates", "github_workflows", "consumer", "jira-close-on-merge.yml"),
        ".github/workflows/jira-close-on-merge.yml",
    ),
    (
        ("templates", "github_workflows", "consumer", "writeback-merge.yml"),
        ".github/workflows/writeback-merge.yml",
    ),
    # Review skill the review workflow's prompt names
    (
        ("templates", "claude_skills", "flywheel-pr-review", "SKILL.md"),
        ".claude/skills/flywheel-pr-review/SKILL.md",
    ),
    # Story-authoring skill an adopter session loads when asked to write a story
    (
        ("templates", "claude_skills", "flywheel-story-author", "SKILL.md"),
        ".claude/skills/flywheel-story-author/SKILL.md",
    ),
    # Story-set authoring skill a Devin Bot follows, and the one line its instructions carry
    (
        ("templates", "agents_skills", "flywheel-story-set-author", "SKILL.md"),
        ".agents/skills/flywheel-story-set-author/SKILL.md",
    ),
    (
        (
            "templates",
            "agents_skills",
            "flywheel-story-set-author",
            "references",
            "bot-instructions.md",
        ),
        ".agents/skills/flywheel-story-set-author/references/bot-instructions.md",
    ),
    # Session-contract hooks: registration and the guard it runs
    (("templates", "claude_settings", "settings.json"), ".claude/settings.json"),
    (("templates", "claude_hooks", "session-guard.mjs"), ".claude/hooks/session-guard.mjs"),
    # Playbook body
    (("playbooks", "router-base.body.md"), "methodology/playbooks/router-base.body.md"),
    # Story template
    (("templates", "stories", "_template.md"), "docs/stories/_template.md"),
    # Execution recipe template
    (
        ("templates", "methodology", "execution-recipe.template.md"),
        "methodology/templates/execution-recipe.template.md",
    ),
    # Interactive-session contract each adopter's CLAUDE.md imports
    (("templates", ".flywheel", "session-contract.md"), ".flywheel/session-contract.md"),
    # Repo hygiene
    (("templates", "repo", ".gitattributes"), ".gitattributes"),
    # Onboarding deck: the current release's slides, copied as bytes
    (("templates", "docs", "Flywheel_Onboarding.pptx"), "docs/flywheel/Flywheel_Onboarding.pptx"),
    # Generated files (source is None)
    (None, ".flywheel/version"),
    (None, ".flywheel/playbook-bindings.yml"),
)

WRAPPER_DESTINATIONS: tuple[str, ...] = (
    ".github/workflows/flywheel-build-and-register.yml",
    ".github/workflows/flywheel-classify-docs-only.yml",
    ".github/workflows/flywheel-populate-story-acus.yml",
    ".github/workflows/flywheel-story-lint.yml",
    ".github/workflows/flywheel-story-post-exec-gate.yml",
    ".github/workflows/flywheel-test-folder-pr-check.yml",
    ".github/workflows/flywheel-test-story-evidence-gate.yml",
    ".github/workflows/flywheel-sync.yml",
    ".github/workflows/flywheel-version-guard.yml",
    ".github/workflows/flywheel-jira-close-on-merge.yml",
    ".github/workflows/flywheel-writeback-merge.yml",
)

# Binary Class A files: written byte-for-byte, never substituted, stamped or
# newline-translated, and checked for presence only.
BINARY_DESTINATIONS: tuple[str, ...] = ("docs/flywheel/Flywheel_Onboarding.pptx",)

CONSUMER_WORKFLOW_DESTINATIONS: tuple[str, ...] = (
    ".github/workflows/sync-stories-to-jira.yml",
    ".github/workflows/populate-story-acus.yml",
    ".github/workflows/story-post-exec-gate.yml",
    ".github/workflows/test-folder-pr-check.yml",
    ".github/workflows/test-story-evidence-gate.yml",
    STORY_PR_SUITE_PATH,
    ".github/workflows/flywheel-materialize.yml",
    ".github/workflows/jira-close-on-merge.yml",
    ".github/workflows/writeback-merge.yml",
)

# Class B (seed-once) templates: rendered once at repo creation, then owned by the
# product team. They are deliberately absent from SKELETON_INVENTORY and
# TEMPLATE_MAP — a Class B path in the manifest would make the orphan-deletion
# contract eat product-owned content on the next upgrade.
SEED_TEMPLATE_MAP: dict[str, tuple[str, ...]] = {
    "requirements": ("templates", "seed", "requirements.template.md"),
    "loop-smoke": ("templates", "seed", "loop-smoke.template.md"),
    "epic": ("templates", "seed", "epic.template.md"),
    "review-checklist": ("templates", "seed", "review-checklist.template.md"),
}

# Exact repo-relative paths that are Class B by definition, each with the reason
# the checker reports when one shows up in a manifest.
SEED_ONCE_EXACT_PATH_REASONS: dict[str, str] = {
    "docs/requirements.md": "seed-once requirements document",
    "docs/review-checklist.md": "seed-once review checklist",
}

SEED_ONCE_EXACT_PATHS: tuple[str, ...] = tuple(SEED_ONCE_EXACT_PATH_REASONS)

# Basename patterns that are Class B wherever they appear under the stories root:
# epic markers and loop-smoke stories are both seeded once and then product-owned.
SEED_ONCE_BASENAME_PATTERNS: tuple[str, ...] = ("epic.md", "loop-smoke*.md")

STORIES_ROOT = "docs/stories/"

TEMPLATE_DESTINATIONS: tuple[str, ...] = (
    "docs/stories/_template.md",
    "methodology/templates/execution-recipe.template.md",
)

MANIFEST_REQUIRED_KEYS: tuple[str, ...] = (
    "flywheel_version",
    "flywheel_package_version",
    "generated_at",
    "materializer_version",
    "files",
)


@dataclass(frozen=True)
class SkeletonManifest:
    """Manifest recording what Flywheel materialized in a target repo."""

    flywheel_version: str
    flywheel_package_version: str
    generated_at: str
    materializer_version: str
    files: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        """Serialize to a JSON-compatible dict."""
        return {
            "flywheel_version": self.flywheel_version,
            "flywheel_package_version": self.flywheel_package_version,
            "generated_at": self.generated_at,
            "materializer_version": self.materializer_version,
            "files": list(self.files),
        }


def build_manifest(
    *,
    flywheel_version: str,
    flywheel_package_version: str,
    materializer_version: str,
    files: tuple[str, ...],
    generated_at: datetime | None = None,
) -> SkeletonManifest:
    """Build a skeleton manifest from resolved context.

    Args:
        flywheel_version: Flywheel version ref (e.g. ``v0.4.16``).
        flywheel_package_version: Package version (e.g. ``0.4.16``).
        materializer_version: Version of the materializer action.
        files: Tuple of destination paths that were materialized.
        generated_at: Timestamp for the manifest; defaults to now (UTC).

    Returns:
        A populated ``SkeletonManifest``.
    """
    ts = generated_at or datetime.now(timezone.utc)
    return SkeletonManifest(
        flywheel_version=flywheel_version,
        flywheel_package_version=flywheel_package_version,
        generated_at=ts.isoformat(),
        materializer_version=materializer_version,
        files=files,
    )


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


_PLACEHOLDER_RE = re.compile(r"YOUR_[A-Z_]+")

_DEAD_ORG = "whiteout59/"

_INSTRUCTION_HEADER = "Copy this file"

_WORKFLOW_PREFIX = ".github/workflows/"


def _strip_leading_dot_slash(rel_path: str) -> str:
    """Drop leading ``./`` segments from *rel_path*.

    Prefix-wise, not character-wise: ``lstrip("./")`` eats every leading ``.``
    and ``/`` character, so a dotfile path such as ``.github/workflows/ci.yml``
    normalizes to ``github/workflows/ci.yml`` and stops matching the seed-once
    paths it should match.
    """
    while rel_path.startswith("./"):
        rel_path = rel_path[2:]
    return rel_path


def classify_seed_once_path(rel_path: str) -> str | None:
    """Return a reason string when *rel_path* is a Class B (seed-once) path, else ``None``.

    Class B paths are rendered once at repo creation and owned by the product team
    afterwards, so they must never appear in the skeleton manifest. Matching is on
    the normalized repo-relative path: the exact seed-once paths, plus ``epic.md``
    markers and ``loop-smoke*.md`` stories anywhere under the stories root.
    """
    normalized = PurePosixPath(_strip_leading_dot_slash(rel_path.strip())).as_posix()

    exact_reason = SEED_ONCE_EXACT_PATH_REASONS.get(normalized)
    if exact_reason is not None:
        return exact_reason

    if normalized.startswith(STORIES_ROOT):
        name = PurePosixPath(normalized).name
        for pattern in SEED_ONCE_BASENAME_PATTERNS:
            if fnmatch(name, pattern):
                return f"seed-once story artifact matching '{pattern}'"

    return None


def check_manifest_class_b_exclusion(repo_root: Path) -> list[str]:
    """Return errors for any Class B (seed-once) path recorded in the manifest.

    Seed-once content is product-owned the moment it is rendered; a manifest entry
    would make it orphan-eligible on the next materialization. Manifest absence or
    shape problems are reported by ``check_manifest_shape``, so they are ignored here.
    """
    manifest_file = repo_root / MANIFEST_PATH
    if not manifest_file.exists():
        return []

    try:
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []

    if not isinstance(data, dict) or not isinstance(data.get("files"), list):
        return []

    errors: list[str] = []
    for entry in data["files"]:
        if not isinstance(entry, str):
            continue
        reason = classify_seed_once_path(entry)
        if reason is not None:
            errors.append(
                f"{MANIFEST_PATH} contains seed-once (Class B) path: {entry} "
                f"({reason}); Class B files are never manifest-tracked"
            )
    return errors


@dataclass
class SkeletonValidationResult:
    """Aggregated result of skeleton validation checks."""

    missing_files: list[str] = field(default_factory=list)
    manifest_errors: list[str] = field(default_factory=list)
    workflow_ref_errors: list[str] = field(default_factory=list)
    playbook_errors: list[str] = field(default_factory=list)
    content_errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not (
            self.missing_files
            or self.manifest_errors
            or self.workflow_ref_errors
            or self.playbook_errors
            or self.content_errors
        )

    def format_errors(self) -> str:
        """Return a human-readable multi-line error summary."""
        lines: list[str] = []
        if self.missing_files:
            lines.append("Missing skeleton files:")
            for f in self.missing_files:
                lines.append(f"  {f}")
        if self.manifest_errors:
            lines.append("Manifest errors:")
            for e in self.manifest_errors:
                lines.append(f"  {e}")
        if self.workflow_ref_errors:
            lines.append("Workflow ref errors:")
            for e in self.workflow_ref_errors:
                lines.append(f"  {e}")
        if self.playbook_errors:
            lines.append("Playbook binding errors:")
            for e in self.playbook_errors:
                lines.append(f"  {e}")
        if self.content_errors:
            lines.append("Content errors:")
            for e in self.content_errors:
                lines.append(f"  {e}")
        return "\n".join(lines)


def check_skeleton_files(repo_root: Path) -> list[str]:
    """Return a list of skeleton inventory paths missing from *repo_root*."""
    missing: list[str] = []
    for rel_path in SKELETON_INVENTORY:
        if not (repo_root / rel_path).exists():
            missing.append(rel_path)
    return missing


def router_skill_paths(repo_root: Path) -> tuple[str, ...]:
    """Return the router skill's paths, derived from ``REPO`` in the bindings file.

    Empty when the bindings file or its ``REPO`` is absent or unreadable — the
    inventory and playbook-binding checks report that. Raises ``ValueError``
    when ``REPO`` yields no valid skill name.
    """
    bindings_path = repo_root / ".flywheel" / "playbook-bindings.yml"
    try:
        repo = extract_bindings(bindings_path.read_text(encoding="utf-8")).get("REPO", "")
    except (OSError, BindingConfigError):
        return ()
    return skill_paths(repo) if repo else ()


def check_router_skill_files(repo_root: Path) -> list[str]:
    """Return the derived router skill paths missing from *repo_root*."""
    return [rel for rel in router_skill_paths(repo_root) if not (repo_root / rel).exists()]


def check_manifest_shape(repo_root: Path) -> list[str]:
    """Validate the skeleton manifest JSON exists and has the required shape.

    Returns a list of error strings (empty if valid).
    """
    manifest_file = repo_root / MANIFEST_PATH
    if not manifest_file.exists():
        return [f"{MANIFEST_PATH} is missing"]

    try:
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        return [f"{MANIFEST_PATH} is not valid JSON: {exc}"]

    if not isinstance(data, dict):
        return [f"{MANIFEST_PATH} top-level value must be an object"]

    errors: list[str] = []
    for key in MANIFEST_REQUIRED_KEYS:
        if key not in data:
            errors.append(f"{MANIFEST_PATH} missing required key: {key}")

    if "files" in data and not isinstance(data["files"], list):
        errors.append(f"{MANIFEST_PATH} 'files' must be a list")

    return errors


def check_skeleton_content(repo_root: Path) -> list[str]:
    """Scan skeleton inventory files for content-level defects.

    Detects:
    - Unsubstituted ``YOUR_[A-Z_]+`` placeholders in any inventory file.
    - Dead-org ``whiteout59/`` references in workflow inventory files only.
    - ``Copy this file`` template instruction headers in any inventory file.

    Missing files are silently skipped (they are already reported by
    ``check_skeleton_files``), and ``BINARY_DESTINATIONS`` are never read.

    Returns a list of named single-line finding strings.
    """
    findings: list[str] = []
    for rel_path in SKELETON_INVENTORY:
        full_path = repo_root / rel_path
        if rel_path in BINARY_DESTINATIONS or not full_path.exists():
            continue
        try:
            text = full_path.read_text(encoding="utf-8")
        except OSError:
            continue

        # (a) Unsubstituted placeholders
        for match in _PLACEHOLDER_RE.finditer(text):
            findings.append(f"{rel_path}: unsubstituted placeholder: {match.group()}")

        # (b) Dead-org references — workflows only
        if rel_path.startswith(_WORKFLOW_PREFIX) and _DEAD_ORG in text:
            findings.append(f"{rel_path}: dead-org reference: {_DEAD_ORG}")

        # (c) Template instruction headers
        if _INSTRUCTION_HEADER in text:
            findings.append(f"{rel_path}: template instruction header: {_INSTRUCTION_HEADER}")

    return findings


WORKFLOWS_DIR = ".github/workflows"

# Pattern spellings that admit a PR into ``fb/<slug>``. Matched as text, not
# evaluated as globs: anything else that merely might match (``f*``) is still a
# finding, because the point is to make the intent explicit.
FB_BRANCH_PATTERNS: frozenset[str] = frozenset({"fb/**", "fb/*", "**"})


def _branch_patterns(value: object) -> list[str] | None:
    if value is None:
        return None
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(item) for item in value]
    return None


def check_workflow_pr_filters(repo_root: Path) -> list[str]:
    """Name every workflow whose ``pull_request`` trigger never fires into ``fb/<slug>``.

    Scans every ``.github/workflows/*.yml`` under *repo_root* — adopter-owned
    files included, not only skeleton inventory. A ``branches`` filter with none
    of ``FB_BRANCH_PATTERNS`` and a ``branches-ignore`` naming one of them are
    findings; a bare ``pull_request`` or one without branch filters is not.
    Unparseable files are skipped with one log line.

    Findings are warnings: callers must not route them into
    ``SkeletonValidationResult`` (whose errors fail the materialize).
    """
    workflows_dir = repo_root / WORKFLOWS_DIR
    if not workflows_dir.is_dir():
        return []

    findings: list[str] = []
    for path in sorted(workflows_dir.glob("*.yml")):
        rel_path = path.relative_to(repo_root).as_posix()
        try:
            workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (yaml.YAMLError, OSError, UnicodeDecodeError) as exc:
            reason = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
            logger.info("%s: skipped by the pull_request filter check: %s", rel_path, reason)
            continue
        if not isinstance(workflow, dict):
            continue
        # PyYAML (YAML 1.1) parses the bare key ``on`` as boolean True.
        triggers = workflow.get(True, workflow.get("on"))
        if not isinstance(triggers, dict):
            continue
        pull_request = triggers.get("pull_request")
        if not isinstance(pull_request, dict):
            continue

        branches = _branch_patterns(pull_request.get("branches"))
        if branches is not None and not FB_BRANCH_PATTERNS.intersection(branches):
            findings.append(
                f"{rel_path}: pull_request filtered to {branches} — its checks never report "
                "on a PR into fb/<slug>; add 'fb/**' or drop the filter (checklist row 2.8)"
            )

        ignored = _branch_patterns(pull_request.get("branches-ignore")) or []
        excluded = [pattern for pattern in ignored if pattern in FB_BRANCH_PATTERNS]
        if excluded:
            findings.append(
                f"{rel_path}: pull_request excludes {', '.join(excluded)} via branches-ignore — "
                "its checks never report on a PR into fb/<slug> (checklist row 2.8)"
            )

    return findings
