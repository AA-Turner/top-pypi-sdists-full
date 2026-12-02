"""Jira field payload construction, ADF conversion, and field-building helpers.

Extracted from sync_stories_to_jira.py to provide focused, reusable
Jira field-building primitives independent of the sync engine.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Collection, Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any

import yaml

from methodology_framework.ci_annotations import emit_annotation
from methodology_framework.jira_discovery import JiraShape
from methodology_framework.story_model import FEATURE_BRANCH_LABEL, StoryMeta
from methodology_framework.story_parser import (
    build_story_file_url,
    derive_phase,
    human_sections,
    parse_estimate_hours,
    render_body,
)

logger = logging.getLogger(__name__)

#: Labels that are Devin pickup triggers and must never be written to Jira from a
#: story-derived label set: the literal ``devin`` (case-insensitive; undocumented
#: manual-bootstrap trigger routing to the org-default playbook) and any ``!``-prefixed
#: macro label (retired playbook-macro trigger). See methodology/devin-vendor-issues.md
#: issues #5 and #7. The deliberately-stamped repo-name routing label is added
#: separately (``playbook_macro`` / ``ensure_routing_label``) and is not subject to this
#: filter.
RESERVED_TRIGGER_LABEL = "devin"

#: A ``depends_on`` / ``parent`` value in this shape is a literal Jira issue key, not a
#: story slug. Story slugs are lowercase-hyphenated by the format spec, so the two
#: namespaces cannot collide. See methodology/followups.md § "Sync should support raw
#: Jira keys in depends_on as a fallback": without this, a dependency on a ticket that
#: has no story file in the checkout resolved to nothing and the link was silently dropped.
JIRA_KEY_RE = re.compile(r"^[A-Z][A-Z0-9]*-[0-9]+$")

#: Jira's hard cap on the description field. A PUT carrying more is rejected with
#: a 400, so the sync fits the body under it instead of failing the run.
JIRA_DESCRIPTION_LIMIT = 32_767

#: Appended to a fitted description. The description is a projection; the story
#: file is canonical, so a truncated projection must point back at it.
TRUNCATION_MARKER = (
    "\n\n---\n"
    "*Description truncated by the Flywheel sync: the story body exceeds Jira's\n"
    "32,767-character limit. The story file is canonical: {story_file_url}*"
)

#: Closes every description: the recipe and the agent audit blocks are not
#: projected, so the reader is pointed at the file that carries them.
DESCRIPTION_FOOTER = (
    "Full story — execution recipe, scoping notes, post-execution notes: {story_file_url}"
)

TRUNCATION_WARNING = (
    "Story %s body is %d characters — %d over Jira's %d-character description "
    "limit; description truncated (%s cut), story file is canonical: %s"
)


# Estimate bucket -> Story Points. Agent points measure authoring throughput,
# not execution capacity; adopters set their own scale via the bindings key.
DEFAULT_STORY_POINTS_BY_ESTIMATE: Mapping[str, int] = MappingProxyType(
    {"1h": 1, "2h": 1, "3h": 2, "4h": 2, "6h": 3, "8h": 3, "12h": 5, "16h": 5, "24h": 8}
)
STORY_POINTS_BINDING_KEY = "STORY_POINTS_BY_ESTIMATE"


def story_points_for(estimate: str | None, mapping: Mapping[str, int]) -> int | None:
    """Story Points for *estimate* under *mapping*, or None when unmapped.

    Both the estimate and the mapping keys are normalized through
    ``parse_estimate_hours``, so a hand-typed ``08h`` or ``8 h`` matches ``"8h"``.
    """
    if not estimate:
        return None
    hours = parse_estimate_hours(estimate)
    if hours is None:
        return None
    for key, points in mapping.items():
        if parse_estimate_hours(key) == hours:
            return points
    return None


def read_story_points_mapping(bindings_path: Path) -> Mapping[str, int]:
    """Read the ``STORY_POINTS_BY_ESTIMATE`` override from a bindings file.

    The override replaces the default wholesale. An absent file, absent or
    empty key, or a malformed value leaves ``DEFAULT_STORY_POINTS_BY_ESTIMATE``
    in force (malformed values are logged).
    """
    try:
        loaded = yaml.safe_load(bindings_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return DEFAULT_STORY_POINTS_BY_ESTIMATE
    except (OSError, yaml.YAMLError) as exc:
        logger.warning(
            "Could not read %s (%s); using the default %s.",
            bindings_path,
            exc,
            STORY_POINTS_BINDING_KEY,
        )
        return DEFAULT_STORY_POINTS_BY_ESTIMATE
    raw = loaded.get(STORY_POINTS_BINDING_KEY) if isinstance(loaded, dict) else None
    if not raw:
        return DEFAULT_STORY_POINTS_BY_ESTIMATE
    valid = isinstance(raw, dict) and all(
        isinstance(k, str)
        and parse_estimate_hours(k) is not None
        and isinstance(v, int)
        and not isinstance(v, bool)
        for k, v in raw.items()
    )
    if not valid:
        logger.warning(
            '%s in %s must map estimates like "8h" to integer points; using the default mapping.',
            STORY_POINTS_BINDING_KEY,
            bindings_path,
        )
        return DEFAULT_STORY_POINTS_BY_ESTIMATE
    return MappingProxyType(dict(raw))


def is_jira_key(value: str) -> bool:
    """Whether *value* is a literal Jira issue key rather than a story slug."""
    return bool(JIRA_KEY_RE.match(value))


def _strip_reserved_trigger_labels(labels: list[str], slug: str) -> list[str]:
    """Drop reserved Devin trigger labels from a story-derived label set.

    Removes the exact string ``devin`` (case-insensitive) and any label beginning
    with ``!``, logging a warning per removal naming the story slug and the offending
    label. Order and all other labels are preserved.
    """
    kept: list[str] = []
    for label in labels:
        if label.lower() == RESERVED_TRIGGER_LABEL or label.startswith("!"):
            logger.warning(
                "Stripping reserved Devin trigger label %r from story %r "
                "(reserved labels are never valid story topic tags; see "
                "methodology/devin-vendor-issues.md #5).",
                label,
                slug,
            )
            continue
        kept.append(label)
    return kept


def _fences_balanced(text: str) -> bool:
    """Whether *text* closes every triple-backtick fence it opens."""
    return text.count("```") % 2 == 0


def fit_description(body: str, story_file_url: str) -> tuple[str, str | None]:
    """Fit *body* under :data:`JIRA_DESCRIPTION_LIMIT`, pointing at the story file.

    Returns ``(text, cut)``: the body unchanged and ``None`` when it already
    fits, otherwise the truncated body with :data:`TRUNCATION_MARKER` appended
    and the kind of cut taken — ``"paragraph"`` for the latest blank-line
    boundary that leaves the markdown fences balanced, ``"hard"`` for a mid-text
    cut when no such boundary exists.
    """
    if len(body) <= JIRA_DESCRIPTION_LIMIT:
        return body, None

    marker = TRUNCATION_MARKER.format(story_file_url=story_file_url)
    budget = JIRA_DESCRIPTION_LIMIT - len(marker)

    boundary = body.rfind("\n\n", 0, budget + 1)
    while boundary > 0:
        kept = body[:boundary]
        if _fences_balanced(kept):
            return kept + marker, "paragraph"
        boundary = body.rfind("\n\n", 0, boundary)

    return body[:budget] + marker, "hard"


def project_description(body: str, story_file_url: str) -> str:
    """The Jira description text for *body*: its human sections plus the footer.

    The footer is appended before :func:`fit_description` runs, so an oversize
    projection still ends with the truncation marker rather than a cut footer.
    """
    sections = render_body(human_sections(body))
    footer = DESCRIPTION_FOOTER.format(story_file_url=story_file_url)
    return f"{sections}\n\n{footer}" if sections else footer


def build_jira_fields(
    story: StoryMeta,
    shape: JiraShape,
    repo_url: str,
    repo_root: Path,
    stories_dir: Path,
    phase_regex: str,
    all_stories: dict[str, StoryMeta] | None = None,
    playbook_macro: str | None = None,
    story_points_by_estimate: Mapping[str, int] | None = None,
) -> dict[str, Any]:
    """Build the Jira fields dict from a StoryMeta.

    When ``playbook_macro`` is set, the routing label is included in the
    ``labels`` list so a newly created ticket is born routed (Devin's
    label-based playbook routing keys on it). The label is added add-only:
    it never displaces the story's own labels or the derived phase label.

    The story-derived label set (frontmatter labels plus any derived phase
    label) is filtered through ``_strip_reserved_trigger_labels`` before the
    routing label is appended, so reserved Devin trigger labels (``devin`` and
    ``!``-prefixed macros) can never reach Jira via a story tag. The routing
    label is added after the filter and is therefore never stripped.

    A story whose enclosing epic is FB-shaped also carries ``feature-branch``:
    the board is where a reviewer sees which branch a ticket's implementation PR
    targets, and the epic marker is not visible there.

    When the project has a Story Points field, a story's ``estimate`` is also
    projected into it through ``story_points_by_estimate`` (default
    ``DEFAULT_STORY_POINTS_BY_ESTIMATE``); subtasks and unmapped estimates
    carry no Story Points key.

    The description is :func:`project_description` of the body — the human
    sections and a footer naming the story file — fitted under Jira's limit.
    """
    is_subtask = story.parent is not None
    issue_type_id = shape.issue_type_subtask if is_subtask else shape.issue_type_story

    estimate_hours = parse_estimate_hours(story.estimate)

    jira_labels = list(story.labels)
    phase = derive_phase(story, stories_dir, phase_regex)
    if phase and phase not in jira_labels:
        jira_labels.append(phase)
    jira_labels = _strip_reserved_trigger_labels(jira_labels, story.slug)
    if playbook_macro and playbook_macro not in jira_labels:
        jira_labels.append(playbook_macro)
    if story.epic_feature_branch and FEATURE_BRANCH_LABEL not in jira_labels:
        jira_labels.append(FEATURE_BRANCH_LABEL)

    story_file_url = build_story_file_url(story, repo_url, repo_root)
    story_file_url = story_file_url.strip("_")

    projected = project_description(story.body, story_file_url)
    description, cut = fit_description(projected, story_file_url)
    if cut is not None:
        warning_args = (
            story.slug,
            len(projected),
            len(projected) - JIRA_DESCRIPTION_LIMIT,
            JIRA_DESCRIPTION_LIMIT,
            cut,
            story_file_url,
        )
        logger.warning(TRUNCATION_WARNING, *warning_args)
        emit_annotation(f"::warning::{TRUNCATION_WARNING % warning_args}")

    fields: dict[str, Any] = {
        "project": {"key": shape.project_key},
        "summary": story.title,
        "description": text_to_adf(description),
        "issuetype": {"id": issue_type_id},
        "labels": jira_labels,
        shape.cf_requirement_ids: (", ".join(story.requirements) if story.requirements else None),
        shape.cf_story_file: story_file_url,
    }

    if estimate_hours is not None:
        fields[shape.cf_agent_estimate] = estimate_hours

    if shape.cf_story_points and not is_subtask:
        points = story_points_for(
            story.estimate,
            DEFAULT_STORY_POINTS_BY_ESTIMATE
            if story_points_by_estimate is None
            else story_points_by_estimate,
        )
        if points is not None:
            fields[shape.cf_story_points] = points

    if is_subtask and story.parent and all_stories is not None:
        parent_key = resolve_slug_to_key(story.parent, all_stories)
        if parent_key:
            fields["parent"] = {"key": parent_key}

    return fields


def text_to_adf(text: str) -> dict[str, Any]:
    """Convert plain markdown text to Atlassian Document Format.

    Uses a simple paragraph-per-block approach. Jira renders markdown
    within ADF text nodes for basic formatting.
    """
    paragraphs: list[dict[str, Any]] = []
    for block in text.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        paragraphs.append(
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": block}],
            }
        )

    if not paragraphs:
        paragraphs.append(
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": " "}],
            }
        )

    return {
        "version": 1,
        "type": "doc",
        "content": paragraphs,
    }


def resolve_slug_to_key(slug: str, all_stories: dict[str, StoryMeta]) -> str | None:
    """Resolve a story slug — or a literal Jira key — to a Jira issue key.

    A value matching :data:`JIRA_KEY_RE` is already a Jira key and is returned as-is
    with no file lookup, so ``depends_on`` can name a ticket that has no story file in
    the checkout (a hand-filed ticket, or one owned by another repo). Anything else is
    a story slug and resolves through the corpus exactly as before, including the
    ``None`` an unresolvable slug returns — callers key their add-only degradation off
    that and must keep seeing it.
    """
    if is_jira_key(slug):
        return slug
    story = all_stories.get(slug)
    if story and story.jira_key:
        return story.jira_key
    return None


def _adf_node_text(node: Any) -> str:
    if not isinstance(node, Mapping):
        return ""
    if node.get("type") == "text":
        return str(node.get("text", ""))
    if node.get("type") == "hardBreak":
        return "\n"
    return "".join(_adf_node_text(child) for child in node.get("content") or [])


def _normalize_blocks(blocks: list[str]) -> str:
    return "\n\n".join(b.strip() for b in blocks if b.strip())


def adf_to_text(doc: Any) -> str:
    """Read an ADF document back as the block text :func:`text_to_adf` wrote.

    Each top-level block contributes the concatenation of its descendant text
    nodes (marks ignored, ``hardBreak`` as a newline); blank blocks are dropped
    and the rest are stripped and joined with one blank line. Jira's editor
    splits and re-marks text nodes and inserts empty paragraphs on save, so this
    is the form a description is compared in, never its ADF JSON.
    """
    if not isinstance(doc, Mapping):
        return ""
    return _normalize_blocks([_adf_node_text(block) for block in doc.get("content") or []])


def _comparable(field_id: str, value: Any, comma_set_fields: Collection[str]) -> Any:
    if value is None:
        return None
    if field_id == "description":
        return adf_to_text(value)
    if field_id in comma_set_fields and isinstance(value, str):
        return frozenset(part.strip() for part in value.split(",") if part.strip()) or None
    if isinstance(value, list):
        return frozenset(
            v.strip() if isinstance(v, str) else json.dumps(v, sort_keys=True) for v in value
        )
    if isinstance(value, Mapping):
        if "key" in value:
            return str(value["key"])
        if "value" in value:
            return str(value["value"]).strip()
        return json.dumps(value, sort_keys=True)
    if isinstance(value, bool):
        return value
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        return value.strip()
    return value


def projection_differs(
    projected: dict[str, Any],
    current: dict[str, Any],
    *,
    comma_set_fields: Collection[str] = (),
) -> list[str]:
    """Return the ids of the *projected* fields whose value differs from *current*.

    *projected* is the UPDATE field set :func:`build_jira_fields` builds;
    *current* is the ticket's raw fields as Jira returns them. Descriptions
    compare as :func:`adf_to_text` block text; lists (labels) compare as sets,
    and so do the comma-joined text fields named in *comma_set_fields*
    (Requirement IDs); a ``parent`` compares by key; ``None`` equals absent;
    numbers compare as floats and strings after ``.strip()``.
    """
    return [
        field_id
        for field_id, value in projected.items()
        if _comparable(field_id, value, comma_set_fields)
        != _comparable(field_id, current.get(field_id), comma_set_fields)
    ]
