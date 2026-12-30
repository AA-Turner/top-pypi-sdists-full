"""Sync planning, transition selection, and action recording for Jira sync.

Extracted from sync_stories_to_jira.py — this module contains the core
orchestration logic: determining transitions, syncing individual stories
(create / update / cancel), issue-link creation, dependency handling,
and action recording. The CLI entry point remains in
sync_stories_to_jira.py, which delegates to this module.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath
from typing import Any

import frontmatter
import requests

from methodology_framework.ci_annotations import emit_annotation
from methodology_framework.done_moves import (
    DoneMoveRefused,
    move_epic_dir_to_done,
)
from methodology_framework.jira_client import JiraClient
from methodology_framework.jira_dedupe import (
    DedupeFinding,
    DedupeIndex,
    format_candidate_warning,
)
from methodology_framework.jira_discovery import (
    STATUS_NAME_BLOCKED,
    STATUS_NAME_DONE,
    STATUS_NAME_IN_PROGRESS,
    STATUS_NAME_IN_REVIEW,
    STATUS_NAME_READY_FOR_AGENT,
    STATUS_NAME_TO_DO,
    STATUS_NAME_WAITING,
    STATUS_NAME_WONT_DO,
    JiraShape,
)
from methodology_framework.jira_fields import (
    build_jira_fields,
    projection_differs,
    resolve_slug_to_key,
)
from methodology_framework.post_exec_gate import is_default_post_exec_block
from methodology_framework.story_discovery import (
    EPIC_MARKER,
    KEYED_EPIC_MARKER_RE,
    discover_epics,
    get_all_story_files,
    tag_story_with_epic,
)
from methodology_framework.story_model import (
    FEATURE_BRANCH_LABEL,
    EpicMeta,
    StoryMeta,
    is_in_done_tier,
)
from methodology_framework.story_parser import (
    build_story_file_url,
    parse_story_file,
)

logger = logging.getLogger(__name__)

# Hard bound on the Waiting-set reconcile sweep's JQL read. The Waiting set is
# small by construction; this is a safety valve, not an expected path.
RECONCILE_WAITING_SET_MAX = 200

# Story-library tier directory holding finished work; a leading segment of the
# stories-root-relative path (see methodology/devin-story-format.md).
DONE_TIER_DIR = "done"

# Separator between the repo URL and the repo-relative path in a Story File URL.
_URL_PATH_MARKER = "/blob/main/"

# Page size for the run's bulk status prefetch (see StatusIndex.prefetch). Not a cap:
# pagination follows nextPageToken until isLast, so the whole project is always read.
STATUS_PREFETCH_PAGE_SIZE = 100
# Auth, rate-limit and network failures surface as RequestException; a malformed
# page as one of the others. Any of them only costs the run its UPDATE skips.
_PROJECTION_PREFETCH_ERRORS = (
    requests.RequestException,
    RuntimeError,
    AttributeError,
    KeyError,
    TypeError,
    ValueError,
)
PROJECTION_PREFETCH_WARNING = (
    "::warning::projection prefetch failed — every UPDATE will PUT as before: {error}"
)
TERMINAL_STATE_DIVERGENCE_MARKER = "[flywheel-terminal-state-divergence:v1]"

# Days of Jira silence after which an In Progress ticket with no open PR is
# treated as stalled. Two days spans a weekend-free working gap without letting
# a dead session hide for a week.
STALL_THRESHOLD_DAYS = 2
STALLED_STORY_MARKER = "[flywheel-stalled-story:v1]"

# Upper bound on the open-PR page the stall predicate reads. A repo with more
# open PRs than this degrades to an inconclusive lookup, which flags rather than
# exempts (see read_open_pr_ticket_references).
OPEN_PR_SCAN_LIMIT = 200


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


def projection_field_ids(shape: JiraShape) -> list[str]:
    """Return the Jira field ids ``build_jira_fields`` writes on UPDATE.

    These are the fields the projection prefetch reads back so an UPDATE whose
    projection already matches Jira can skip its PUT. An optional custom field
    the shape does not carry (Story Points) is not requested.
    """
    candidates = [
        "summary",
        "description",
        "labels",
        "parent",
        shape.cf_story_file,
        shape.cf_requirement_ids,
        shape.cf_agent_estimate,
        shape.cf_story_points,
    ]
    return [field_id for field_id in candidates if field_id]


@dataclass
class StatusIndex:
    """The run's Jira status map, served from one bulk JQL prefetch.

    The sync used to read a ticket's status with one ``/issue/{key}`` GET per story
    plus one per dependency, which makes an ``--all`` pass cost O(N+M) reads and put
    the corpus on a collision course with Jira's rate limits (followups.md § "Dep
    reconciliation skips unchanged stories — JQL-prefetch is the durable fix at
    scale"). One paginated project-wide search fills this index instead, and every
    status decision — transition selection, dependency gating, Waiting-set promotion,
    epic terminality — becomes a local dict lookup. Writes are unchanged: a transition
    still fires only where the current status diverges from the computed target.

    ``story_file_urls`` carries the sync-owned Story File linkage from the same read,
    which is what the dual-ticket orphan sweep judges duplicates by.

    A key the prefetch did not return — e.g. a dependency in another Jira project,
    reachable now that ``depends_on`` accepts raw keys — falls back to a single memoized
    GET, so cross-project gating keeps working without reintroducing per-story reads. An
    unreadable key degrades to ``None`` (unknown), which every caller already treats as
    "not Done".
    """

    statuses: dict[str, str] = field(default_factory=dict)
    story_file_urls: dict[str, str | None] = field(default_factory=dict)
    projections: dict[str, dict[str, Any]] | None = None
    client: JiraClient | None = None
    fallback_reads: int = 0

    @classmethod
    def prefetch(
        cls, client: JiraClient, projection_fields: list[str] | None = None
    ) -> StatusIndex:
        """Build the index for *client*'s project with one paginated JQL search.

        In dry-run the search is a no-op (``_post`` is dry-run-gated), so the index
        comes back empty and every lookup returns ``None`` — exactly the "no live
        read" posture dry-run had before.

        With *projection_fields* (METH-170) the same search also reads every
        issue's current values for those fields into ``projections``, which the
        UPDATE pass compares its projection against. If that widened search fails
        on any page, its partial result is discarded, one warning is emitted, and
        the status read is retried exactly as before without the extra fields;
        ``projections`` stays ``None`` and every UPDATE PUTs.
        """
        statuses: dict[str, str] = {}
        story_file_urls: dict[str, str | None] = {}
        projections: dict[str, dict[str, Any]] | None = None
        rows: list[Any] | None = None
        if projection_fields:
            try:
                rows = client.search_project_issue_states(
                    page_size=STATUS_PREFETCH_PAGE_SIZE, fields=projection_fields
                )
            except _PROJECTION_PREFETCH_ERRORS as exc:
                emit_annotation(PROJECTION_PREFETCH_WARNING.format(error=exc))
                rows = None
        if rows is None:
            rows = client.search_project_issue_states(page_size=STATUS_PREFETCH_PAGE_SIZE)
        else:
            projections = {}
        for row in rows:
            key, status, story_file_url = row[0], row[1], row[2]
            statuses[key] = status
            story_file_urls[key] = story_file_url
            if projections is not None and len(row) > 3:
                projections[key] = row[3]
        return cls(
            statuses=statuses,
            story_file_urls=story_file_urls,
            projections=projections,
            client=client,
        )

    def status_of(self, key: str) -> str | None:
        """The status id for *key*, or ``None`` when it cannot be determined."""
        if key in self.statuses:
            return self.statuses[key]
        client = self.client
        if client is None or client.dry_run:
            return None
        try:
            status = client.get_issue_status(key)
        except requests.RequestException as exc:
            logger.warning(
                "Could not read Jira status for %s outside the prefetched project: %s. "
                "Treating it as unknown.",
                key,
                exc,
            )
            return None
        self.fallback_reads += 1
        self.statuses[key] = status
        return status


def backfill_dependency_keys_from_index(
    all_stories: dict[str, StoryMeta],
    status_index: StatusIndex,
    repo_url: str,
    repo_root: Path,
    *,
    exclude: Iterable[str] = (),
) -> list[str]:
    """Resolve unkeyed dependencies through the prefetch's Story File URLs.

    A ticket's key reaches its story file one merged writeback PR after the ticket
    exists, so a dependency inside that window is unkeyed on ``main`` although Jira
    holds its ticket. For every unkeyed, non-canceled story named in some story's
    ``depends_on`` (and not in *exclude*), the one prefetched key whose Story File URL
    is that story's URL is set as its ``jira_key`` **in all_stories only** — no Jira
    request, no frontmatter write; the dependency's own writeback persists it. Two keys
    on one URL resolve nothing (the dual-ticket orphan sweep's territory).

    Returns the sorted slugs it resolved.
    """
    excluded = set(exclude)
    named = {slug for story in all_stories.values() for slug in story.depends_on}
    keys_by_url: dict[str, list[str]] = {}
    for key, url in status_index.story_file_urls.items():
        if url:
            keys_by_url.setdefault(url, []).append(key)

    resolved: list[str] = []
    for slug, story in sorted(all_stories.items()):
        if story.jira_key is not None or story.is_canceled:
            continue
        if slug not in named or slug in excluded:
            continue
        keys = keys_by_url.get(build_story_file_url(story, repo_url, repo_root), [])
        if len(keys) == 1:
            story.jira_key = keys[0]
            resolved.append(slug)
            logger.info(
                "Resolved %s -> %s from the project prefetch; its story file is "
                "unkeyed on main (writeback pending)",
                slug,
                keys[0],
            )
        elif len(keys) > 1:
            logger.warning(
                "Dependency %s is unkeyed on main and its Story File URL is carried by "
                "%s — not resolving it; the dual-ticket orphan sweep owns duplicates.",
                slug,
                " and ".join(sorted(keys)),
            )
    return resolved


@dataclass
class OrphanTicket:
    """A duplicate ticket the sync's own Story File linkage proves is an orphan."""

    duplicate_key: str
    canonical_key: str
    slug: str
    story_file_url: str


# Jira key shape: PROJECT-123. Anchored, so anything else (a slug, a sentence,
# a truncated key) is not attributed to a project and is treated as foreign.
_JIRA_KEY_SHAPE_RE = re.compile(r"^([A-Z][A-Z0-9]*)-\d+$")

# The same shape found anywhere inside free text (a branch name, a PR title),
# bounded so PROJ-12 does not match inside PROJ-123.
_JIRA_KEY_IN_TEXT_RE = re.compile(r"\b[A-Z][A-Z0-9]*-\d+\b")

# The four categories every discovered story is accounted for under. A story is
# in exactly one of them in every run log, so "the sync saw it and said nothing"
# is not a reachable state (METH-91).
ACTION_CREATED = "created"
ACTION_UPDATED = "updated"
ACTION_UNCHANGED = "unchanged"
ACTION_SKIPPED = "skipped"

# Accounting categories, in the order the summary line totals them.
ACCOUNTING_CATEGORIES = (ACTION_CREATED, ACTION_UPDATED, ACTION_UNCHANGED, ACTION_SKIPPED)


@dataclass(frozen=True)
class ForeignKeyedStory:
    """A discovered story whose ``jira_key`` names a project this run is not bound to."""

    slug: str
    jira_key: str
    path: Path
    reason: str


@dataclass(frozen=True)
class TerminalStateDivergence:
    """An active story whose Jira ticket is already terminal."""

    jira_key: str
    story_path: str
    status: str

    @property
    def marker(self) -> str:
        pair = json.dumps(
            {"status": self.status, "story_path": self.story_path},
            separators=(",", ":"),
            sort_keys=True,
        )
        return f"{TERMINAL_STATE_DIVERGENCE_MARKER} {pair}"

    @property
    def comment(self) -> str:
        return (
            f"{self.marker}\n"
            f"Terminal-state divergence: Jira reports {self.status}, but "
            f"{self.story_path} is still an active story. Active story semantics "
            "expect this ticket to remain non-terminal until the story is retired "
            "under done/ or renamed with an underscore prefix. No status was changed."
        )


@dataclass(frozen=True)
class StalledStory:
    """An In Progress ticket with no recent Jira activity and no open PR."""

    jira_key: str
    story_path: str
    days_stalled: int

    @property
    def marker(self) -> str:
        # days_stalled is deliberately absent from the pair: it grows by one every
        # day, and a marker that carries it would make the daily cron re-comment
        # forever on the same stall.
        pair = json.dumps(
            {"status": STATUS_NAME_IN_PROGRESS, "story_path": self.story_path},
            separators=(",", ":"),
            sort_keys=True,
        )
        return f"{STALLED_STORY_MARKER} {pair}"

    @property
    def comment(self) -> str:
        return (
            f"{self.marker}\n"
            f"Stalled story: this ticket has been {STATUS_NAME_IN_PROGRESS} with no Jira "
            f"activity for {self.days_stalled} day(s), and no open PR in the repository "
            f"references {self.jira_key} by branch name or title (story: {self.story_path}). "
            "An agent session ends In Progress only by PR-open \u2192 In Review, or "
            f"{STATUS_NAME_BLOCKED}/{STATUS_NAME_WAITING} with its reason. No status was "
            "changed \u2014 adjudication is human."
        )


@dataclass(frozen=True)
class BlockedResurrection:
    """An unkeyed active story whose same-slug ``done/``-tier twin carries a key."""

    slug: str
    story_path: str
    done_twin_path: str
    existing_key: str


@dataclass(frozen=True)
class StoryOutcome:
    """What the run did about one discovered story, for the accounting log."""

    slug: str
    path: Path
    category: str  # one of ACCOUNTING_CATEGORIES
    jira_key: str | None = None
    reason: str = ""

    @property
    def line(self) -> str:
        """The story's accounting line, e.g. ``skipped: <reason>``."""
        rendered = f"{self.category}: {self.reason}" if self.reason else self.category
        key = f" [{self.jira_key}]" if self.jira_key else ""
        return f"{self.slug}{key} — {rendered}"


@dataclass
class SyncAction:
    """A planned create/update/transition operation."""

    action: str  # "create", "update", "transition", "link", "cancel",
    # "epic_created", "epic_updated", "parent_set"
    slug: str
    jira_key: str | None = None
    details: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Assignee lifecycle policy
# ---------------------------------------------------------------------------

# Policy values
POLICY_SERVICE_ACCOUNT = "service_account"
POLICY_PROJECT_OWNER = "project_owner"
POLICY_NONE = "none"  # clear/leave-empty on transition into this status
POLICY_NO_CHANGE = "no_change"  # leave assignee untouched

# Status -> assignee policy. Applied at transition time by every sync-issued
# transition. Keyed by canonical status name (jira_discovery.STATUS_NAME_*).
ASSIGNEE_POLICY: dict[str, str] = {
    STATUS_NAME_TO_DO: POLICY_NONE,
    STATUS_NAME_WAITING: POLICY_NONE,
    STATUS_NAME_READY_FOR_AGENT: POLICY_SERVICE_ACCOUNT,
    STATUS_NAME_IN_PROGRESS: POLICY_NO_CHANGE,
    STATUS_NAME_IN_REVIEW: POLICY_PROJECT_OWNER,
    STATUS_NAME_BLOCKED: POLICY_PROJECT_OWNER,
    STATUS_NAME_DONE: POLICY_NO_CHANGE,
    STATUS_NAME_WONT_DO: POLICY_NO_CHANGE,
}

# Sentinel returned by determine_transition for tickets the execution side
# owns (In Progress / In Review). Distinct from None (terminal/protected
# skip) so the recorded transition_skipped action carries the right reason
# ("in_flight" vs "terminal_state"). Never a real Jira transition ID.
IN_FLIGHT = "__in_flight__"

# Sentinel returned by determine_transition when the ticket is already sitting
# in the computed target status, so the sync must NOT re-issue the transition.
# Re-issuing (e.g. Ready -> Ready, Waiting -> Waiting) generates a status
# "transition" event that re-fires Devin's pickup automation and spawns a
# duplicate session on a ticket that merely sat where it was (RWY-11 incident,
# 2026-07-21). Distinct from None / IN_FLIGHT so the recorded transition_skipped
# action carries reason "already_in_target". Never a real Jira transition ID.
ALREADY_IN_TARGET = "__already_in_target__"

# Pickup comment posted (with an @-mention) alongside the Ready-for-AI-agent
# assignment.
READY_PICKUP_COMMENT = "this ticket is ready for AI-agent pickup."


def _transition_to_status_name(shape: JiraShape, transition_id: str) -> str | None:
    """Map a transition ID back to the canonical name of the status it targets.

    The assignee policy is keyed by status, but the sync issues transitions by
    ID. This reverse map lets a caller that just issued ``transition_id`` look
    up the policy for the status the ticket lands in.
    """
    mapping = {
        shape.transition_to_do: STATUS_NAME_TO_DO,
        shape.transition_ready_for_agent: STATUS_NAME_READY_FOR_AGENT,
        shape.transition_in_progress: STATUS_NAME_IN_PROGRESS,
        shape.transition_in_review: STATUS_NAME_IN_REVIEW,
        shape.transition_blocked: STATUS_NAME_BLOCKED,
        shape.transition_wont_do: STATUS_NAME_WONT_DO,
        shape.transition_waiting: STATUS_NAME_WAITING,
        shape.transition_done: STATUS_NAME_DONE,
    }
    return mapping.get(transition_id)


def _transition_destination_status(shape: JiraShape, transition_id: str) -> str | None:
    """Map a transition ID to the status ID the transition lands the ticket in.

    Used by :func:`determine_transition` for no-op suppression: a transition
    whose destination equals the ticket's current status is a no-op that would
    still emit a status-change event and re-fire Devin's pickup automation, so
    the sync skips it. Only the transitions the sync itself issues are mapped;
    ``None`` for anything else.
    """
    mapping = {
        shape.transition_to_do: shape.status_to_do,
        shape.transition_ready_for_agent: shape.status_ready_for_agent,
        shape.transition_waiting: shape.status_waiting,
    }
    return mapping.get(transition_id)


def apply_assignee_policy(
    client: JiraClient,
    issue_key: str,
    new_status: str | None,
    shape: JiraShape,
    service_account_id: str | None,
    action: SyncAction,
) -> None:
    """Apply the status->assignee policy for a sync-issued transition.

    Records the outcome on ``action.details['assignee']`` and never raises:
    an assignment or mention-comment failure is logged and recorded but must
    never fail the enclosing transition (story AC). Assignment/comment calls
    are dry-run-gated inside the client, so in dry-run this only records the
    *intended* assignment with no network calls.
    """
    policy = ASSIGNEE_POLICY.get(new_status) if new_status is not None else None
    if policy is None or policy == POLICY_NO_CHANGE:
        return

    result: dict[str, Any] = {"policy": policy}

    # Resolve the target account id (None = clear) or degrade to no_change.
    if policy == POLICY_NONE:
        account_id: str | None = None
    elif policy == POLICY_SERVICE_ACCOUNT:
        if not service_account_id:
            result["applied"] = False
            result["degraded_to"] = POLICY_NO_CHANGE
            result["reason"] = "no_service_account"
            action.details["assignee"] = result
            return
        account_id = service_account_id
    elif policy == POLICY_PROJECT_OWNER:
        if not shape.project_lead_account_id:
            result["applied"] = False
            result["degraded_to"] = POLICY_NO_CHANGE
            result["reason"] = "no_project_lead"
            action.details["assignee"] = result
            return
        account_id = shape.project_lead_account_id
    else:  # pragma: no cover - defensive; ASSIGNEE_POLICY values are closed
        return

    result["account_id"] = account_id
    result["applied"] = "dry_run" if client.dry_run else True

    try:
        client.assign_issue(issue_key, account_id)
    except Exception as exc:  # noqa: BLE001 - assignment must never fail the transition
        logger.warning(
            "Assignee policy: failed to assign %s to %r (policy=%s): %s. "
            "Transition is unaffected.",
            issue_key,
            account_id,
            policy,
            exc,
        )
        result["applied"] = False
        result["error"] = str(exc)
        action.details["assignee"] = result
        return

    # Ready-for-AI-agent gets an @-mention pickup comment, atomically with the
    # assignment (same code path).
    if policy == POLICY_SERVICE_ACCOUNT and account_id:
        try:
            client.add_mention_comment(issue_key, account_id, READY_PICKUP_COMMENT)
            result["mention_comment"] = "dry_run" if client.dry_run else True
        except Exception as exc:  # noqa: BLE001 - comment must never fail the transition
            logger.warning(
                "Assignee policy: assigned %s but failed to post pickup mention "
                "comment: %s. Transition is unaffected.",
                issue_key,
                exc,
            )
            result["mention_comment"] = False
            result["mention_error"] = str(exc)

    action.details["assignee"] = result


def ensure_routing_label(
    client: JiraClient,
    issue_key: str,
    playbook_macro: str | None,
    action: SyncAction,
    *,
    born_routed: bool = False,
) -> None:
    """Ensure the playbook routing label is present before a Ready-for-AI-agent
    transition (pre-transition backstop for pre-existing tickets).

    Records the outcome on ``action.details['routing_label']`` and never raises:
    a label-add failure is logged and recorded but must never fail the enclosing
    CREATE or transition (story AC — same non-fatal discipline as the assignee
    policy). When ``playbook_macro`` is falsy the sync is running without a
    configured macro, so nothing is stamped. When ``born_routed`` is True the
    ticket was created by this run and already carries the label in its CREATE
    payload, so the API write is skipped (no redundant PUT). The add itself is
    dry-run-gated inside the client.
    """
    if not playbook_macro:
        return

    result: dict[str, Any] = {"label": playbook_macro}

    if born_routed:
        result["applied"] = "skipped_born_routed"
        action.details["routing_label"] = result
        return

    result["applied"] = "dry_run" if client.dry_run else True
    try:
        client.add_label(issue_key, playbook_macro)
    except Exception as exc:  # noqa: BLE001 - label stamping must never fail the transition
        logger.warning(
            "Routing label: failed to add %r to %s: %s. Transition is unaffected.",
            playbook_macro,
            issue_key,
            exc,
        )
        result["applied"] = False
        result["error"] = str(exc)

    action.details["routing_label"] = result


# ---------------------------------------------------------------------------
# Sync logic
# ---------------------------------------------------------------------------


def determine_transition(
    story: StoryMeta,
    all_stories: dict[str, StoryMeta],
    client: JiraClient | None,
    shape: JiraShape,
    status_index: StatusIndex | None = None,
    branch_probe: FeatureBranchProbe | None = None,
) -> str | None:
    """Determine the target transition for a story.

    Status reads come from *status_index* when the caller supplies one, making this a
    local computation over the run's single bulk prefetch instead of one GET for the
    story plus one per dependency. Without an index the per-key client reads are used,
    which is the pre-prefetch behavior the parity tests compare against.

    Returns the transition ID based on depends_on resolution and manual-gate;
    None if the ticket is in a protected state (Done / Won't do / Blocked —
    human-only); the ``IN_FLIGHT`` sentinel if the ticket is In Progress /
    In Review — the execution side owns those, and the sync must never demote
    an in-flight ticket back to Ready-for-AI-agent (CTWR-36 incident,
    2026-07-21: demotion re-fires the pickup automation → duplicate session);
    or the ``ALREADY_IN_TARGET`` sentinel if the ticket already sits in the
    computed target status, so the sync issues no no-op transition (RWY-11
    incident, 2026-07-21: a Ready→Ready re-issue emits a "transitioned into
    Ready" event that re-fires pickup and spawns a duplicate session).
    """
    current_status: str | None = None
    if story.jira_key and client:
        if client.dry_run:
            logger.info(
                "[DRY RUN] Would check terminal status for %s (%s)",
                story.jira_key,
                story.slug,
            )
        else:
            current_status = (
                status_index.status_of(story.jira_key)
                if status_index is not None
                else client.get_issue_status(story.jira_key)
            )
            if current_status in shape.protected_statuses:
                status_name = {
                    shape.status_done: "DONE",
                    shape.status_wont_do: "WON'T DO",
                    shape.status_blocked: "BLOCKED",
                }.get(current_status, current_status)
                logger.info(
                    "Skipping transition for %s — current status is "
                    "protected (%s); only human action can move it.",
                    story.jira_key,
                    status_name,
                )
                return None
            if current_status in shape.in_flight_statuses:
                status_name = {
                    shape.status_in_progress: "IN PROGRESS",
                    shape.status_in_review: "IN REVIEW",
                }.get(current_status, current_status)
                logger.info(
                    "Skipping transition for %s — ticket is in flight (%s); "
                    "the execution side owns it.",
                    story.jira_key,
                    status_name,
                )
                return IN_FLIGHT

    has_manual_gate = "manual-gate" in story.labels

    if has_manual_gate:
        target = shape.transition_to_do
    else:
        target = shape.transition_ready_for_agent
        if story.depends_on:
            all_resolved = True
            hold_reason: str | None = None
            for dep_slug in story.depends_on:
                dep_key = resolve_slug_to_key(dep_slug, all_stories)
                if not dep_key:
                    all_resolved = False
                    hold_reason = f"dep_unresolved:{dep_slug}"
                    break
                if client and not client.dry_run:
                    dep_status = (
                        status_index.status_of(dep_key)
                        if status_index is not None
                        else client.get_issue_status(dep_key)
                    )
                    if dep_status != shape.status_done:
                        all_resolved = False
                        hold_reason = f"dep_not_done:{dep_slug}"
                        break
                else:
                    all_resolved = False
                    break

            if not all_resolved:
                if hold_reason is not None:
                    logger.info(
                        "Holding %s in Waiting — %s", story.jira_key or story.slug, hold_reason
                    )
                target = shape.transition_waiting

        if target == shape.transition_ready_for_agent and branch_probe is not None:
            hold = feature_branch_hold_reason(story, all_stories, branch_probe)
            if hold is not None:
                logger.info("Holding %s in Waiting — %s", story.jira_key or story.slug, hold)
                target = shape.transition_waiting

    # No-op suppression: if the ticket is already sitting in the computed
    # target status, issue nothing. Re-issuing the transition (Ready→Ready,
    # Waiting→Waiting) emits a status-change event that re-fires Devin's pickup
    # automation and spawns a duplicate session (RWY-11 incident, 2026-07-21).
    # current_status is None in dry-run (no live read) — the transition is
    # recorded but never executed there, so suppression is unnecessary.
    if current_status is not None and current_status == _transition_destination_status(
        shape, target
    ):
        logger.info(
            "Skipping transition for %s — ticket is already in the target "
            "status; issuing a no-op transition would re-fire pickup.",
            story.jira_key,
        )
        return ALREADY_IN_TARGET

    return target


def apply_transition(
    story: StoryMeta,
    all_stories: dict[str, StoryMeta],
    client: JiraClient,
    actions: list[SyncAction],
    shape: JiraShape,
    service_account_id: str | None = None,
    playbook_macro: str | None = None,
    born_routed: bool = False,
    status_index: StatusIndex | None = None,
    branch_probe: FeatureBranchProbe | None = None,
) -> None:
    """Evaluate and apply the target transition for an already-synced story.

    Split out of sync_story()'s three inline call sites so that transition
    evaluation can run in a second pass, after every target story's jira_key
    has been resolved into ``all_stories`` (see ``run_sync_passes``). This
    makes the transition outcome independent of the order in which stories
    are processed. The decision logic lives entirely in
    ``determine_transition`` and is unchanged; this helper only records the
    resulting action and performs the Jira mutation (skipped in dry-run).
    """
    if not story.jira_key:
        return
    transition_id = determine_transition(
        story, all_stories, client, shape, status_index, branch_probe
    )
    if transition_id is None or transition_id in (IN_FLIGHT, ALREADY_IN_TARGET):
        if transition_id == IN_FLIGHT:
            skip_reason = "in_flight"
        elif transition_id == ALREADY_IN_TARGET:
            skip_reason = "already_in_target"
        else:
            skip_reason = "terminal_state"
        actions.append(
            SyncAction(
                action="transition_skipped",
                slug=story.slug,
                jira_key=story.jira_key,
                details={"reason": skip_reason},
            )
        )
    else:
        transition_action = SyncAction(
            action="transition",
            slug=story.slug,
            jira_key=story.jira_key,
            details={"transition_id": transition_id},
        )
        actions.append(transition_action)
        # Pre-transition backstop: ensure the routing label is on the ticket
        # BEFORE it lands in Ready-for-AI-agent, so Devin's label-based routing
        # fires correctly on the edge transition. Ordered strictly before the
        # transition; skipped for tickets created this run (already born routed).
        if transition_id == shape.transition_ready_for_agent:
            ensure_routing_label(
                client,
                story.jira_key,
                playbook_macro,
                transition_action,
                born_routed=born_routed,
            )
        if not client.dry_run:
            client.transition_issue(story.jira_key, transition_id)
        apply_assignee_policy(
            client,
            story.jira_key,
            _transition_to_status_name(shape, transition_id),
            shape,
            service_account_id,
            transition_action,
        )


def find_terminal_state_divergences(
    stories: dict[str, StoryMeta],
    status_index: StatusIndex,
    shape: JiraShape,
    stories_dir: Path,
    repo_root: Path,
) -> list[TerminalStateDivergence]:
    """Find active stories whose synced Jira ticket is Done or Won't do.

    Only *unexecuted* stories are divergences. The loop manufactures the
    terminal-ticket-plus-active-story state on every closure — the ticket goes Done
    at merge and the story file waits in the active tier until the populate sweep
    retires it — so an executed story in that window is normal and logged as such.
    The unexecuted signal is the post-execution block still at template default,
    read through the shipped matcher rather than a second parser.
    """
    terminal_names = {
        shape.status_done: STATUS_NAME_DONE,
        shape.status_wont_do: STATUS_NAME_WONT_DO,
    }
    divergences: list[TerminalStateDivergence] = []
    for story in stories.values():
        if not story.jira_key or story.is_canceled or is_in_done_tier(story.path, stories_dir):
            continue
        status_id = status_index.status_of(story.jira_key)
        if status_id is None:
            continue
        status = terminal_names.get(status_id)
        if status is None:
            continue
        try:
            story_path = story.path.relative_to(repo_root).as_posix()
        except ValueError:
            story_path = story.path.as_posix()
        try:
            content = story.path.read_text(encoding="utf-8")
        except OSError as exc:
            # An unreadable story cannot be judged executed; flagging it keeps the
            # divergence loud rather than silently exempt.
            logger.warning(
                "Could not read %s to judge execution state (%s); treating it as unexecuted.",
                story_path,
                exc,
            )
        else:
            if not is_default_post_exec_block(content):
                logger.info(
                    "%s: %s (story: %s) — terminal + populated — retire pending (normal)",
                    story.jira_key,
                    status,
                    story_path,
                )
                continue
        divergences.append(
            TerminalStateDivergence(
                jira_key=story.jira_key,
                story_path=story_path,
                status=status,
            )
        )
    return sorted(divergences, key=lambda item: (item.jira_key, item.story_path))


def _adf_text(node: Any) -> str:
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return "".join(_adf_text(child) for child in node)
    if not isinstance(node, dict):
        return ""
    text = str(node.get("text", ""))
    content = _adf_text(node.get("content", []))
    separator = "\n" if node.get("type") in {"paragraph", "heading", "listItem"} else ""
    return f"{text}{content}{separator}"


def _issue_comment_bodies(client: JiraClient, jira_key: str) -> list[str]:
    bodies: list[str] = []
    start_at = 0
    while True:
        data = client._get(
            f"/issue/{jira_key}/comment",
            params={
                "startAt": str(start_at),
                "maxResults": "100",
                "orderBy": "created",
            },
        )
        comments = data.get("comments", [])
        bodies.extend(_adf_text(comment.get("body", {})).strip() for comment in comments)
        start_at += len(comments)
        if not comments or start_at >= int(data.get("total", start_at)):
            return bodies


def report_terminal_state_divergences(
    divergences: list[TerminalStateDivergence],
    client: JiraClient,
) -> None:
    """Post when the latest marker-bearing comment does not match the pair."""
    for divergence in divergences:
        try:
            comments = _issue_comment_bodies(client, divergence.jira_key)
        except Exception as exc:  # noqa: BLE001 - reporting must not abort normal sync work
            logger.warning(
                "Could not read comments for terminal-state divergence %s (%s): %s. "
                "Posting the marker so the divergence is not silent.",
                divergence.jira_key,
                divergence.story_path,
                exc,
            )
            comments = []
        latest = next(
            (body for body in reversed(comments) if TERMINAL_STATE_DIVERGENCE_MARKER in body),
            None,
        )
        if latest is not None and divergence.marker in latest:
            continue
        try:
            client.add_comment(divergence.jira_key, divergence.comment)
        except Exception as exc:  # noqa: BLE001 - reporting must not abort normal sync work
            logger.error(
                "Could not report terminal-state divergence for %s (%s): %s",
                divergence.jira_key,
                divergence.story_path,
                exc,
            )


def read_open_pr_ticket_references(cwd: Path | None = None) -> set[str] | None:
    """Return every Jira key referenced by an open PR's branch name or title.

    ``None`` means the lookup was inconclusive — gh missing, non-zero exit,
    unparseable output. Callers treat that as "no PR", so the failure direction
    of this predicate is *flag*: a spurious nudge comment costs a human glance,
    while a missed stall cost twelve days of invisibility (CTWR-74). This is the
    inverse of the create-guard's direction, where a false positive would block
    a legitimate create.

    Uses the gh CLI already on the sync's path with the GH_TOKEN the workflow
    exports for writeback — no new credential.
    """
    try:
        result = subprocess.run(
            [
                "gh",
                "pr",
                "list",
                "--state",
                "open",
                "--limit",
                str(OPEN_PR_SCAN_LIMIT),
                "--json",
                "headRefName,title",
            ],
            capture_output=True,
            text=True,
            cwd=cwd,
            check=False,
        )
    except OSError as exc:
        logger.warning("Could not list open PRs for the stall check (%s); treating as no PR.", exc)
        return None
    if result.returncode != 0:
        logger.warning(
            "gh pr list failed for the stall check (%s); treating as no PR.",
            result.stderr.strip() or result.stdout.strip(),
        )
        return None
    try:
        prs = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        logger.warning("Could not parse open PR list for the stall check (%s).", exc)
        return None
    if not isinstance(prs, list):
        logger.warning("Unexpected open PR list shape for the stall check; treating as no PR.")
        return None
    keys: set[str] = set()
    for pr in prs:
        if not isinstance(pr, dict):
            continue
        for value in (pr.get("headRefName"), pr.get("title")):
            if isinstance(value, str):
                keys.update(_JIRA_KEY_IN_TEXT_RE.findall(value))
    return keys


def _parse_jira_timestamp(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        logger.warning("Could not parse Jira timestamp %r for the stall check.", value)
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def find_stalled_stories(
    stories: dict[str, StoryMeta],
    status_index: StatusIndex,
    shape: JiraShape,
    stories_dir: Path,
    repo_root: Path,
    client: JiraClient,
    now: datetime | None = None,
    threshold_days: int = STALL_THRESHOLD_DAYS,
) -> list[StalledStory]:
    """Find synced stories whose ticket is In Progress, silent, and PR-less.

    The In Progress counterpart of the Waiting-set reconcile sweep (METH-38
    lineage): status is only truthful if something re-examines it, and nothing
    did for In Progress. Runs on every sync pass — including a scheduled
    ``mode=all`` run with no changed story files, which is the only pass a
    stalled repo produces at all.
    """
    if client.dry_run:
        return []
    candidates = [
        story
        for story in stories.values()
        if story.jira_key
        and not story.is_canceled
        and not is_in_done_tier(story.path, stories_dir)
        and status_index.status_of(story.jira_key) == shape.status_in_progress
    ]
    if not candidates:
        return []

    activity = dict(client.search_issue_activity_in_status(shape.status_in_progress))
    pr_keys = read_open_pr_ticket_references(repo_root)
    moment = now if now is not None else datetime.now(UTC)
    threshold = timedelta(days=threshold_days)

    stalled: list[StalledStory] = []
    for story in candidates:
        jira_key = story.jira_key
        if jira_key is None:
            continue
        updated_raw = activity.get(jira_key)
        if updated_raw is None:
            # The activity read did not return it, so the ticket is no longer
            # confirmably In Progress (it moved between the two reads). Nothing
            # to flag about a ticket whose status this run cannot pin down.
            continue
        updated = _parse_jira_timestamp(updated_raw)
        if updated is None:
            continue
        silence = moment - updated
        if silence <= threshold:
            continue
        if pr_keys is not None and jira_key in pr_keys:
            continue
        try:
            story_path = story.path.relative_to(repo_root).as_posix()
        except ValueError:
            story_path = story.path.as_posix()
        stalled.append(
            StalledStory(
                jira_key=jira_key,
                story_path=story_path,
                days_stalled=silence.days,
            )
        )
    return sorted(stalled, key=lambda item: (item.jira_key, item.story_path))


def report_stalled_stories(stalled: list[StalledStory], client: JiraClient) -> None:
    """Comment once per stall, on the divergence guard's marker/dedupe contract.

    The comment is the point: it bumps the ticket's activity and notifies
    watchers, which is what restores board visibility. Posting is best-effort —
    a stall never fails the run.
    """
    for stall in stalled:
        try:
            comments = _issue_comment_bodies(client, stall.jira_key)
        except Exception as exc:  # noqa: BLE001 - reporting must not abort normal sync work
            logger.warning(
                "Could not read comments for stalled story %s (%s): %s. "
                "Posting the marker so the stall is not silent.",
                stall.jira_key,
                stall.story_path,
                exc,
            )
            comments = []
        latest = next(
            (body for body in reversed(comments) if STALLED_STORY_MARKER in body),
            None,
        )
        if latest is not None and stall.marker in latest:
            continue
        try:
            client.add_comment(stall.jira_key, stall.comment)
        except Exception as exc:  # noqa: BLE001 - reporting must not abort normal sync work
            logger.warning(
                "Could not comment on stalled story %s (%s): %s",
                stall.jira_key,
                stall.story_path,
                exc,
            )


def log_stalled_stories(stalled: list[StalledStory]) -> None:
    """Emit the stall set as warnings. Warn-grade only: the run still passes."""
    logger.warning(
        "Found %d In Progress ticket(s) with no open PR and no recent Jira activity "
        "(threshold: %d day(s)) — warning only, status unchanged:",
        len(stalled),
        STALL_THRESHOLD_DAYS,
    )
    for stall in stalled:
        logger.warning(
            "  - %s: stalled %d day(s) (story: %s)",
            stall.jira_key,
            stall.days_stalled,
            stall.story_path,
        )
        emit_annotation(
            f"::warning::{stall.jira_key} has been {STATUS_NAME_IN_PROGRESS} for "
            f"{stall.days_stalled} day(s) with no open PR and no Jira activity "
            f"(story: {stall.story_path})"
        )


def detect_and_report_stalled_stories(
    stories: dict[str, StoryMeta],
    status_index: StatusIndex,
    shape: JiraShape,
    stories_dir: Path,
    repo_root: Path,
    client: JiraClient,
) -> list[StalledStory]:
    """Run the stall sweep end to end, absorbing its own failures.

    The sweep is a diagnostic bolted beside the sync's real work, so anything it
    raises is logged and dropped: neither a Jira read nor a gh hiccup may change
    the run's exit status.
    """
    try:
        stalled = find_stalled_stories(
            stories,
            status_index,
            shape,
            stories_dir,
            repo_root,
            client,
        )
    except Exception as exc:  # noqa: BLE001 - the stall sweep may not fail the run
        logger.warning("Stalled-story detection failed (%s); continuing.", exc)
        return []
    if not stalled:
        return []
    report_stalled_stories(stalled, client)
    log_stalled_stories(stalled)
    return stalled


def log_terminal_state_divergences(
    divergences: list[TerminalStateDivergence],
) -> None:
    """Emit the complete divergence set for the run's non-zero exit."""
    logger.error(
        "Found %d active story file(s) whose Jira ticket is terminal — failing the run:",
        len(divergences),
    )
    for divergence in divergences:
        logger.error(
            "  - %s: %s (story: %s)",
            divergence.jira_key,
            divergence.status,
            divergence.story_path,
        )


def find_blocked_resurrections(
    stories: list[StoryMeta],
    stories_dir: Path,
    repo_root: Path,
) -> list[BlockedResurrection]:
    """Find unkeyed active stories whose ``done/``-tier twin already has a key.

    That pair is a resurrection of already-executed work, whatever put the stale
    copy back in the active tier (four incidents, four causes: METH-85, the
    RWY-27 near-miss, METH-104, METH-107). Creating for it mints a duplicate
    ticket, so the create is refused instead. A done twin *without* a key proves
    no identity and blocks nothing, and an ``_``-canceled predecessor is not a
    done twin at all — re-filing its slug still creates.
    """
    candidates = {
        story.slug: story
        for story in stories
        if story.jira_key is None
        and not story.is_canceled
        and not is_in_done_tier(story.path, stories_dir)
    }
    if not candidates:
        return []

    def _relative(path: Path) -> str:
        try:
            return path.relative_to(repo_root).as_posix()
        except ValueError:
            return path.as_posix()

    blocked: list[BlockedResurrection] = []
    for path in get_all_story_files(stories_dir):
        if not is_in_done_tier(path, stories_dir):
            continue
        slug = path.stem.lstrip("_")
        candidate = candidates.get(slug)
        if candidate is None:
            continue
        try:
            twin = parse_story_file(path)
        except Exception:
            # An unparseable done twin cannot prove the slug was already filed;
            # the corpus load reports it separately.
            logger.warning("Could not parse done-tier story file: %s", path, exc_info=True)
            continue
        if twin.has_authoring_stage or twin.jira_key is None:
            continue
        blocked.append(
            BlockedResurrection(
                slug=slug,
                story_path=_relative(candidate.path),
                done_twin_path=_relative(path),
                existing_key=twin.jira_key,
            )
        )
    return sorted(blocked, key=lambda item: (item.slug, item.story_path))


def log_blocked_resurrections(blocked: list[BlockedResurrection]) -> None:
    """Emit the complete blocked set for the run's non-zero exit."""
    logger.error(
        "Refused to create %d ticket(s) for story file(s) whose done/-tier twin is "
        "already filed — failing the run:",
        len(blocked),
    )
    for item in blocked:
        logger.error(
            "  - %s: %s is unkeyed but %s already carries %s. This is a resurrected "
            "copy of executed work, not new work; remove or retire the active file "
            "(the sync will not do it for you).",
            item.slug,
            item.story_path,
            item.done_twin_path,
            item.existing_key,
        )


def clear_jira_key_in_frontmatter(path: Path) -> None:
    """Null out a story's ``jira_key`` frontmatter after a proven-stale read.

    Only ever reached behind the sync's explicit ``--null-stale-keys`` opt-in
    (see :func:`handle_stale_bound_key`): a 404 alone is not proof the ticket is
    gone rather than merely unreadable by this run's auth context, so the
    default is warn-only and the frontmatter is left untouched.
    """
    post = frontmatter.load(str(path))
    post.metadata["jira_key"] = None
    path.write_text(frontmatter.dumps(post), encoding="utf-8", newline="\n")


def write_jira_key_to_frontmatter(path: Path, jira_key: str) -> None:
    """Write the jira_key back to a story or epic-marker file's frontmatter.

    Used for both story files and epic markers — the frontmatter shape
    is the same (``jira_key`` scalar), so the created Epic key is written back
    through the exact same mechanism synced stories use.
    """
    post = frontmatter.load(str(path))
    post.metadata["jira_key"] = jira_key
    path.write_text(frontmatter.dumps(post), encoding="utf-8", newline="\n")


def rename_epic_marker_to_key(epic: EpicMeta, repo_root: Path | None = None) -> Path | None:
    """Rename an epic's ``epic.md`` marker to ``<KEY>.md`` and repoint *epic*.

    Makes an epic's synced state visible at the directory level. The rename
    happens in the working tree, so both writeback modes (direct ``git add`` of
    the stories dir, and the pull-request worktree snapshot) record it as a git
    rename with no mode-specific handling. Uses ``git mv`` when the marker is
    inside a git work tree so the rename is staged directly, and falls back to a
    plain filesystem rename otherwise.

    Returns the new path, or ``None`` when nothing was renamed (already keyed,
    no key yet, or a file already occupies the target name).
    """
    key = epic.jira_key
    if key is None or epic.path.name != EPIC_MARKER:
        return None
    if not KEYED_EPIC_MARKER_RE.match(f"{key}.md"):
        # Not a real Jira key (e.g. a dry-run placeholder) — never touch disk.
        return None
    target = epic.path.with_name(f"{key}.md")
    if target.exists():
        logger.warning(
            "Not renaming %s to %s for epic '%s' — target already exists.",
            epic.path,
            target,
            epic.slug,
        )
        return None

    cwd = repo_root if repo_root is not None else epic.path.parent
    # Safe: list-form subprocess (no shell=True), fixed git argv.
    moved = subprocess.run(
        ["git", "mv", str(epic.path), str(target)],
        capture_output=True,
        text=True,
        cwd=str(cwd),
        check=False,
    )
    if moved.returncode != 0:
        epic.path.rename(target)
    epic.path = target
    logger.info("Renamed epic marker to %s for epic '%s'", target.name, epic.slug)
    return target


def _heal_epic_file_url(
    epic: EpicMeta,
    client: JiraClient,
    actions: list[SyncAction],
    shape: JiraShape,
    repo_url: str | None,
    repo_root: Path | None,
) -> None:
    """Rewrite an Epic's Story File field when its marker path changed.

    The field is built from the marker's repo path, so a marker rename or an
    epic-directory move (active tier -> ``done/``) leaves Jira pointing at a
    dead link. Live mode reads the current value first and skips the write when
    it already matches.

    Only called for epics whose key came from frontmatter, i.e. whose marker
    path is already the committed one. Healing straight after a same-run rename
    would repoint the field at a path that only exists in the working tree, and
    an unmerged writeback (pull-request mode) would then miss the URL dedupe
    guard on the next run and mint a duplicate Epic (METH-56 AC3). The heal
    lands on the following run instead, once the rename is in the tree.
    """
    key = epic.jira_key
    if key is None or not repo_url or repo_root is None or not shape.cf_story_file:
        return
    url = _build_epic_file_url(epic, repo_url, repo_root)
    if not url:
        return
    action = SyncAction(
        action="epic_story_file_healed",
        slug=epic.slug,
        jira_key=key,
        details={"story_file": url},
    )
    if client.dry_run:
        actions.append(action)
        return
    current = client.get_issue(key).get("fields", {}).get(shape.cf_story_file)
    if current == url:
        return
    action.details["previous_story_file"] = current
    actions.append(action)
    client.update_issue(key, {shape.cf_story_file: url})


def _resolve_epic_parent_key(
    story: StoryMeta,
    epic_key_by_slug: dict[str, str] | None,
) -> str | None:
    """Resolve the Epic issue key a story's issue-level parent should point at.

    Returns the directory-derived Epic key, or ``None`` when there is no open
    epic to parent to. Stories that carry a frontmatter ``parent:`` (Subtask
    semantics) are deliberately excluded: epic membership must never route
    through the Subtask path, so those keep their existing parent untouched.
    """
    if not epic_key_by_slug:
        return None
    if story.parent is not None:
        return None
    if not story.epic_slug:
        return None
    return epic_key_by_slug.get(story.epic_slug)


def _record_parent_set(
    actions: list[SyncAction],
    slug: str,
    jira_key: str | None,
    epic_key: str,
) -> None:
    actions.append(
        SyncAction(
            action="parent_set",
            slug=slug,
            jira_key=jira_key,
            details={"parent": epic_key},
        )
    )


def _update_epic_summary(
    epic: EpicMeta,
    client: JiraClient,
    actions: list[SyncAction],
) -> None:
    """Update an existing Jira Epic's summary, only when it changed.

    In dry-run the action is recorded without a network read. In live mode the
    current summary is read first and the UPDATE is skipped when unchanged —
    the same no-op discipline the story UPDATE path follows.
    """
    key = epic.jira_key
    if key is None:
        return
    if client.dry_run:
        actions.append(
            SyncAction(
                action="epic_updated",
                slug=epic.slug,
                jira_key=key,
                details={"summary": epic.title},
            )
        )
        return

    current = client.get_issue(key).get("fields", {}).get("summary")
    if current == epic.title:
        return
    actions.append(
        SyncAction(
            action="epic_updated",
            slug=epic.slug,
            jira_key=key,
            details={"summary": epic.title, "previous_summary": current},
        )
    )
    client.update_issue(key, {"summary": epic.title})


def _build_epic_file_url(
    epic: EpicMeta,
    repo_url: str,
    repo_root: Path,
) -> str | None:
    """Build the GitHub URL of an ``epic.md``, or None if it is not under the repo.

    Mirrors :func:`build_story_file_url`'s form so an Epic's Story File field
    is directly comparable with the story-side values.
    """
    try:
        rel_path = epic.path.relative_to(repo_root).as_posix()
    except ValueError:
        logger.warning(
            "Epic file %s is not under repo root %s — skipping epic dedupe guard.",
            epic.path,
            repo_root,
        )
        return None
    return f"{repo_url}{_URL_PATH_MARKER}{rel_path}"


def _prior_epic_file_urls(epic: EpicMeta, epic_file_url: str) -> list[str]:
    """URLs the epic marker plausibly carried before a path change.

    Derived from the current URL alone — no state file. Two path changes can
    move a marker while its Jira Epic still points at the old link: the marker
    rename (``epic.md`` <-> ``<KEY>.md``) and the epic-directory move into the
    ``done/`` tier. Their combination is derived too, so a marker that was
    renamed *and* moved between runs still resolves.
    """
    base, sep, rel = epic_file_url.partition(_URL_PATH_MARKER)
    if not sep:
        return []
    rel_path = PurePosixPath(rel)

    swapped = _swapped_marker_path(rel_path, epic.jira_key)
    candidates: list[PurePosixPath] = [] if swapped is None else [swapped]
    for path in (rel_path, swapped):
        if path is None:
            continue
        stripped = _path_without_done_tier(path)
        if stripped is not None:
            candidates.append(stripped)

    urls: list[str] = []
    for candidate in candidates:
        url = f"{base}{sep}{candidate.as_posix()}"
        if url != epic_file_url and url not in urls:
            urls.append(url)
    return urls


def _swapped_marker_path(rel_path: PurePosixPath, jira_key: str | None) -> PurePosixPath | None:
    """The other marker filename form for *rel_path*, or None if not derivable.

    A keyed marker's prior form is always ``epic.md``. The reverse direction
    needs a key to substitute, so it is only derivable when the marker carries
    one in frontmatter.
    """
    name = rel_path.name
    if KEYED_EPIC_MARKER_RE.match(name):
        return rel_path.with_name(EPIC_MARKER)
    if name == EPIC_MARKER and jira_key and KEYED_EPIC_MARKER_RE.match(f"{jira_key}.md"):
        return rel_path.with_name(f"{jira_key}.md")
    return None


def _path_without_done_tier(rel_path: PurePosixPath) -> PurePosixPath | None:
    """*rel_path* with its first ``done/`` segment removed, or None if it has none.

    The segment leads the stories-root-relative path, so in the repo-relative
    path it is the first segment equal to ``done``.
    """
    parts = list(rel_path.parts)
    if DONE_TIER_DIR not in parts:
        return None
    del parts[parts.index(DONE_TIER_DIR)]
    return PurePosixPath(*parts)


def _find_existing_epic(
    epic: EpicMeta,
    client: JiraClient,
    shape: JiraShape,
    epic_file_url: str | None,
) -> str | None:
    """Resolve an Epic that already exists for *epic*, or None to create one.

    Lookup order: the marker's frontmatter ``jira_key`` (a direct GET, no URL
    search), then *epic_file_url*, then the prior-URL variants derivable from
    it. First hit wins; no hit means the caller creates.

    Never hard-fails the sync: a project whose shape has no Story File field,
    or a search that errors, degrades to a logged warning and the pre-guard
    create behavior.
    """
    if epic.jira_key:
        try:
            client.get_issue(epic.jira_key)
        except Exception as exc:  # noqa: BLE001 — dedupe must never fail the sync
            logger.warning(
                "Epic key lookup failed for '%s' (%s) — falling back to URL search.",
                epic.slug,
                exc,
            )
        else:
            return epic.jira_key
    if not epic_file_url:
        return None
    if not shape.cf_story_file:
        logger.warning(
            "Story File custom field not available for Epics — skipping dedupe guard "
            "for epic '%s'.",
            epic.slug,
        )
        return None
    try:
        for url in [epic_file_url, *_prior_epic_file_urls(epic, epic_file_url)]:
            found = client.search_by_story_file_url(url)
            if found:
                return found
        return None
    except Exception as exc:  # noqa: BLE001 — dedupe must never fail the sync
        logger.warning(
            "Epic dedupe search failed for '%s' (%s) — falling back to create.",
            epic.slug,
            exc,
        )
        return None


def sync_epics(
    epic_index: dict[Path, EpicMeta],
    client: JiraClient,
    actions: list[SyncAction],
    shape: JiraShape,
    repo_url: str | None = None,
    repo_root: Path | None = None,
    branch_probe: FeatureBranchProbe | None = None,
    status_index: StatusIndex | None = None,
) -> dict[str, str]:
    """Create/maintain one Jira Epic per open epic directory.

    Runs *before* story processing so that stories can be parented to their
    epic's Epic key in the same run. For each open epic:

    - a null ``jira_key`` creates a Jira Epic (summary from the marker title),
      writes the created key back into the marker's frontmatter, and renames the
      marker ``epic.md`` -> ``<KEY>.md``;
    - an FB-shaped epic that was just created or dedupe-adopted gets its
      ``fb/<slug>`` branch pushed from the checkout's tip when the remote lacks
      it (see :func:`ensure_feature_branch`; skipped when *repo_root* is None);
    - every open FB-shaped epic whose ``fb/<slug>`` exists on origin then has the
      default branch merged into it (see
      :func:`merge_default_branch_into_feature_branch`; skipped when *repo_root*
      is None, and before any git call when the Epic is terminal in Jira — read
      from *status_index* when given — or its status cannot be read);
    - an existing key updates the summary only when it changed, converges a
      legacy ``epic.md`` filename to ``<KEY>.md``, and heals the Epic's Story
      File field when the marker's repo path changed.

    Closed epics (marker in the ``done/`` tier) generate no CREATE/UPDATE actions;
    they only get their Story File field healed, since the retirement rename moved
    the marker. Closure itself is never pushed to Jira: the operator declares it
    there and the sweep records it by position. Jira-side epic edits are never
    written back to the marker — the repo stays authoritative for epic *content*.

    Returns a ``{epic_slug: epic_jira_key}`` map for open epics, consumed by
    story processing to converge each story's issue-level parent.
    """
    epic_key_by_slug: dict[str, str] = {}
    for epic_dir in sorted(epic_index.keys()):
        epic = epic_index[epic_dir]

        if epic.is_closed:
            if epic.jira_key:
                # A closed epic's directory moves under done/, so its Story File
                # link is the one most likely to be stale.
                _heal_epic_file_url(epic, client, actions, shape, repo_url, repo_root)
            continue

        if epic.jira_key is None:
            epic_file_url = (
                _build_epic_file_url(epic, repo_url, repo_root)
                if repo_url and repo_root is not None
                else None
            )

            # Dedupe guard: the epic.md jira_key writeback may not have reached
            # main yet (pull-request writeback mode), so a null key does not mean
            # the Epic does not exist. Search by the epic-file URL first and adopt.
            if not client.dry_run:
                existing_key = _find_existing_epic(epic, client, shape, epic_file_url)
                if existing_key:
                    logger.info(
                        "Dedupe: found existing Epic %s for epic '%s' via JQL lookup",
                        existing_key,
                        epic.slug,
                    )
                    epic.jira_key = existing_key
                    write_jira_key_to_frontmatter(epic.path, existing_key)
                    rename_epic_marker_to_key(epic, repo_root)
                    actions.append(
                        SyncAction(
                            action="epic_created",
                            slug=epic.slug,
                            jira_key=existing_key,
                            details={"summary": epic.title, "dedupe": True},
                        )
                    )
                    _label_feature_branch_epic(epic, client, actions)
                    _create_epic_feature_branch(epic, client, actions, repo_root, branch_probe)
                    _merge_default_into_epic_feature_branch(
                        epic, client, actions, repo_root, branch_probe, shape, status_index
                    )
                    epic_key_by_slug[epic.slug] = existing_key
                    continue

            create_action = SyncAction(
                action="epic_created",
                slug=epic.slug,
                details={"summary": epic.title},
            )
            actions.append(create_action)
            if client.dry_run:
                epic.jira_key = f"DRY-RUN-EPIC-{epic.slug}"
                create_action.jira_key = epic.jira_key
                logger.info("[DRY RUN] Would create Epic for epic '%s'", epic.slug)
            else:
                result = client.create_epic(epic.title, epic_file_url)
                new_key = result.get("key")
                if new_key:
                    epic.jira_key = str(new_key)
                    create_action.jira_key = epic.jira_key
                    write_jira_key_to_frontmatter(epic.path, epic.jira_key)
                    logger.info("Created Epic %s for epic '%s'", epic.jira_key, epic.slug)
                    rename_epic_marker_to_key(epic, repo_root)
            _create_epic_feature_branch(epic, client, actions, repo_root, branch_probe)
        else:
            _update_epic_summary(epic, client, actions)
            # An epic.md that already carries a key predates the keyed-marker
            # convention (or its key was written by hand): converge the filename
            # and repoint the Jira Story File field at wherever the marker now is.
            if not client.dry_run:
                rename_epic_marker_to_key(epic, repo_root)
            _heal_epic_file_url(epic, client, actions, shape, repo_url, repo_root)

        _label_feature_branch_epic(epic, client, actions)
        _merge_default_into_epic_feature_branch(
            epic, client, actions, repo_root, branch_probe, shape, status_index
        )

        if epic.jira_key:
            epic_key_by_slug[epic.slug] = epic.jira_key

    return epic_key_by_slug


def _label_feature_branch_epic(
    epic: EpicMeta,
    client: JiraClient,
    actions: list[SyncAction],
) -> None:
    """Tag an FB-shaped epic's Jira Epic with the ``feature-branch`` label.

    Runs on the create, dedupe-adopt and update legs, so an epic that gains the flag
    after its Epic exists picks the label up on the next sync. The add is
    add-only (``update.labels`` ``add`` verb, see :meth:`JiraClient.add_label`)
    and idempotent server-side, so re-running never churns labels and never
    displaces a human's. A default-branch-shaped epic is left untouched rather
    than having the label removed — the sync does not own Jira's label set.

    The one exception is a *story* that leaves an FB-shaped epic: the label
    would otherwise keep telling a reviewer the implementation PR targets a
    feature branch it no longer targets, so the UPDATE path removes
    ``feature-branch`` from that story's issue (``label_removed``, see
    :meth:`JiraClient.remove_label`). Epics are still never un-labeled.
    """
    if not epic.feature_branch or epic.jira_key is None:
        return
    actions.append(
        SyncAction(
            action="epic_labeled",
            slug=epic.slug,
            jira_key=epic.jira_key,
            details={"label": FEATURE_BRANCH_LABEL, "target_branch": epic.target_branch},
        )
    )
    client.add_label(epic.jira_key, FEATURE_BRANCH_LABEL)


def _create_epic_feature_branch(
    epic: EpicMeta,
    client: JiraClient,
    actions: list[SyncAction],
    repo_root: Path | None,
    branch_probe: FeatureBranchProbe | None,
) -> None:
    if not epic.feature_branch or not epic.jira_key or repo_root is None:
        return
    action = ensure_feature_branch(epic, repo_root, client.dry_run)
    if action is None:
        return
    actions.append(action)
    if action.action == "fb_branch_created" and branch_probe is not None and not client.dry_run:
        branch_probe.mark_present(str(action.details["branch"]))


def remote_branch_exists(branch: str, repo_root: Path | None) -> bool | None:
    """Return whether ``origin`` has ``refs/heads/<branch>``; ``None`` if the probe failed."""
    # Safe: list-form subprocess (no shell=True), fixed git argv.
    proc = subprocess.run(
        ["git", "ls-remote", "--heads", "origin", branch],
        capture_output=True,
        text=True,
        cwd=str(repo_root) if repo_root is not None else None,
        check=False,
    )
    if proc.returncode != 0:
        logger.warning(
            "Could not probe origin for branch %s: %s", branch, (proc.stderr or "").strip()
        )
        return None
    return any(
        line.split("\t", 1)[-1] == f"refs/heads/{branch}" for line in proc.stdout.splitlines()
    )


def default_branch_name(repo_root: Path | None) -> str:
    """Return the checkout's default branch from ``origin/HEAD`` (``main`` if unset)."""
    # Safe: list-form subprocess (no shell=True), fixed git argv.
    proc = subprocess.run(
        ["git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
        capture_output=True,
        text=True,
        cwd=str(repo_root) if repo_root is not None else None,
        check=False,
    )
    ref = proc.stdout.strip() if proc.returncode == 0 else ""
    return ref.removeprefix("origin/") or "main"


@dataclass
class FeatureBranchProbe:
    """Per-run cache of FB-branch existence and merged-into-default answers.

    Every hold decision in a run (target-set transitions and the Waiting sweep)
    asks the same few questions per epic; each is answered by git at most once.
    A failed probe reads as "absent" / "not merged", so the story holds in
    Waiting rather than being routed at a branch nobody has confirmed.

    :meth:`ancestry` is the tri-state answer the epic-retirement path needs
    (``None`` when git could not say); :meth:`is_merged` is the holds' boolean
    view of the same cached probe.
    """

    repo_root: Path | None = None
    default_branch: str | None = None
    _exists: dict[str, bool] = field(default_factory=dict)
    _ancestry: dict[str, bool | None] = field(default_factory=dict)
    _ancestry_errors: dict[str, str] = field(default_factory=dict)

    def branch_exists(self, branch: str) -> bool:
        if branch not in self._exists:
            self._exists[branch] = bool(remote_branch_exists(branch, self.repo_root))
        return self._exists[branch]

    def mark_present(self, branch: str) -> None:
        self._exists[branch] = True

    def is_merged(self, branch: str) -> bool:
        return self.branch_exists(branch) and self.ancestry(branch) is True

    def ancestry(self, branch: str) -> bool | None:
        """Whether ``origin/<branch>``'s tip is an ancestor of ``origin/<default>``.

        Both refs are fetched first. ``True``/``False`` come only from a clean
        ``merge-base --is-ancestor`` exit 0/1; a failed fetch or any other probe
        exit is ``None``, with git's stderr kept for :meth:`ancestry_error`, so a
        transient failure never reads as "not merged" to the retirement path.
        """
        if branch not in self._ancestry:
            self._ancestry[branch] = self._probe_ancestry(branch)
        return self._ancestry[branch]

    def ancestry_error(self, branch: str) -> str:
        """git's stderr from the failed fetch or probe behind ``ancestry(branch) is None``."""
        return self._ancestry_errors.get(branch, "")

    def _probe_ancestry(self, branch: str) -> bool | None:
        if self.default_branch is None:
            self.default_branch = default_branch_name(self.repo_root)
        cwd = str(self.repo_root) if self.repo_root is not None else None
        # Safe: list-form subprocess (no shell=True), fixed git argv. The fetch
        # only updates the remote-tracking refs the ancestry check reads.
        fetched = subprocess.run(
            [
                "git",
                "fetch",
                "--quiet",
                "origin",
                f"+refs/heads/{branch}:refs/remotes/origin/{branch}",
                f"+refs/heads/{self.default_branch}:refs/remotes/origin/{self.default_branch}",
            ],
            capture_output=True,
            text=True,
            cwd=cwd,
            check=False,
        )
        if fetched.returncode != 0:
            self._ancestry_errors[branch] = (fetched.stderr or "").strip()
            return None
        proc = subprocess.run(
            [
                "git",
                "merge-base",
                "--is-ancestor",
                f"origin/{branch}",
                f"origin/{self.default_branch}",
            ],
            capture_output=True,
            text=True,
            cwd=cwd,
            check=False,
        )
        if proc.returncode in (0, 1):
            return proc.returncode == 0
        self._ancestry_errors[branch] = (proc.stderr or "").strip()
        return None


def feature_branch_hold_reason(
    story: StoryMeta,
    all_stories: dict[str, StoryMeta],
    branch_probe: FeatureBranchProbe,
) -> str | None:
    """Return the FB-related reason *story* must wait, or ``None`` if it may be Ready.

    ``fb_branch_missing:<epic-slug>`` — the story's FB-shaped epic has no
    ``fb/<epic-slug>`` on origin, so there is nothing to open its PR against.
    ``dep_on_unmerged_fb:<dep-slug>`` — a dependency lives in a different
    FB-shaped epic (or the story is flat) and that epic's branch has not merged
    into the default branch, so its code is not where this story's PR lands.
    Same-epic dependencies share the branch and are never held here.
    """
    if story.epic_feature_branch and story.epic_slug:
        if not branch_probe.branch_exists(f"fb/{story.epic_slug}"):
            return f"fb_branch_missing:{story.epic_slug}"
    for dep_slug in story.depends_on:
        dep = all_stories.get(dep_slug)
        if dep is None or not dep.epic_feature_branch or not dep.epic_slug or dep.epic_closed:
            continue
        if dep.epic_slug == story.epic_slug:
            continue
        if not branch_probe.is_merged(f"fb/{dep.epic_slug}"):
            return f"dep_on_unmerged_fb:{dep_slug}"
    return None


def ensure_feature_branch(epic: EpicMeta, repo_root: Path, dry_run: bool) -> SyncAction | None:
    """Create ``fb/<epic-slug>`` on origin from the checkout's tip if it is absent.

    Create-only: an existing branch is never touched (no action), and a failed
    probe pushes nothing. A refused push is returned as
    ``fb_branch_create_failed`` with git's stderr and annotated as a CI error;
    the caller keeps going and the run fails at the end (see
    :func:`fb_branch_create_failures`). Dry-run records the create, pushes nothing.
    """
    branch = f"fb/{epic.slug}"
    exists = remote_branch_exists(branch, repo_root)
    if exists is None:
        logger.warning("Not creating %s for epic '%s' — origin probe failed.", branch, epic.slug)
        return None
    if exists:
        return None
    if dry_run:
        logger.info("[DRY RUN] Would push %s for epic '%s'", branch, epic.slug)
        return SyncAction(
            action="fb_branch_created",
            slug=epic.slug,
            jira_key=epic.jira_key,
            details={"branch": branch, "dry_run": True},
        )
    # Safe: list-form subprocess (no shell=True), fixed git argv.
    proc = subprocess.run(
        ["git", "push", "origin", f"HEAD:refs/heads/{branch}"],
        capture_output=True,
        text=True,
        cwd=str(repo_root),
        check=False,
    )
    if proc.returncode != 0:
        error = (proc.stderr or "").strip()
        emit_annotation(
            f"::error::Could not create feature branch {branch} for epic '{epic.slug}' "
            f"({epic.jira_key}): the sync's push identity needs a bypass on the "
            f"ruleset governing fb/* branches. git said: {error}"
        )
        return SyncAction(
            action="fb_branch_create_failed",
            slug=epic.slug,
            jira_key=epic.jira_key,
            details={"branch": branch, "error": error},
        )
    logger.info("Created %s for epic '%s'", branch, epic.slug)
    return SyncAction(
        action="fb_branch_created",
        slug=epic.slug,
        jira_key=epic.jira_key,
        details={"branch": branch},
    )


def fb_branch_create_failures(actions: list[SyncAction]) -> list[SyncAction]:
    """Return the run's refused FB-branch pushes; any one fails the run."""
    return [a for a in actions if a.action == "fb_branch_create_failed"]


LOOP_APP_GIT_NAME = "flywheel-loop[bot]"
LOOP_APP_GIT_EMAIL = "154758707+flywheel-loop[bot]@users.noreply.github.com"
PUSH_REJECTION_STALE = "stale"
PUSH_REJECTION_REFUSED = "refused"
_GIT_IDENTITY_ENV = (
    "GIT_AUTHOR_NAME",
    "GIT_AUTHOR_EMAIL",
    "GIT_COMMITTER_NAME",
    "GIT_COMMITTER_EMAIL",
)


def classify_push_rejection(stderr: str) -> str:
    """Classify a failed ``git push`` by git's own wording in *stderr*.

    ``stale`` — a ``! [rejected]`` line with ``(fetch first)`` or
    ``non-fast-forward``: the branch moved since our fetch. ``refused`` —
    everything else: a ``! [remote rejected]`` line (ruleset / protected-branch
    hook, GitHub's GH006/GH013), an authentication or permission error, or text
    matching neither pattern, so an unknown rejection fails loud.
    """
    lines = stderr.splitlines()
    if any("! [remote rejected]" in line for line in lines):
        return PUSH_REJECTION_REFUSED
    if any(
        "! [rejected]" in line and ("(fetch first)" in line or "non-fast-forward" in line)
        for line in lines
    ):
        return PUSH_REJECTION_STALE
    return PUSH_REJECTION_REFUSED


def fb_default_merge_conflict_comment(branch: str, paths: list[str]) -> str:
    """The Epic comment posted when the default branch conflicts with *branch*."""
    return (
        f"Default branch cannot be merged into {branch} automatically — conflicts in: "
        f"{', '.join(paths)}. Resolve with a PR into {branch}; the sync resumes merging "
        "once the branch contains the default branch's tip."
    )


def _git(
    argv: list[str], cwd: Path, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    # Safe: list-form subprocess (no shell=True), fixed git argv.
    return subprocess.run(
        ["git", *argv],
        capture_output=True,
        text=True,
        cwd=str(cwd),
        env=env,
        check=False,
    )


def _merge_and_push(branch: str, default_branch: str, repo_root: Path) -> tuple[str, Any]:
    """Merge ``origin/<default>`` into a detached worktree of ``origin/<branch>`` and push.

    Returns ``("pushed", sha)``, ``("conflict", paths)``, ``("rejected", stderr)``
    for a refused or stale push, or ``("error", stderr)`` when git failed before
    the push. The worktree is always removed, so the sync's own checkout is never
    left mid-merge.
    """
    worktree = Path(tempfile.mkdtemp(prefix="fb-default-merge-"))
    try:
        added = _git(["worktree", "add", "--detach", str(worktree), f"origin/{branch}"], repo_root)
        if added.returncode != 0:
            return "error", (added.stderr or "").strip()
        # The identity is pinned by -c; inherited GIT_AUTHOR_*/GIT_COMMITTER_*
        # variables would override it, so they are dropped for the merge.
        env = {k: v for k, v in os.environ.items() if k not in _GIT_IDENTITY_ENV}
        merged = _git(
            [
                "-c",
                f"user.name={LOOP_APP_GIT_NAME}",
                "-c",
                f"user.email={LOOP_APP_GIT_EMAIL}",
                "merge",
                "--no-ff",
                f"origin/{default_branch}",
                "-m",
                f"merge {default_branch} into {branch} (sync)",
            ],
            worktree,
            env=env,
        )
        if merged.returncode != 0:
            unmerged = _git(["diff", "--name-only", "--diff-filter=U"], worktree)
            paths = sorted(p for p in unmerged.stdout.splitlines() if p)
            _git(["merge", "--abort"], worktree)
            if paths:
                return "conflict", paths
            return "error", ((merged.stderr or "") + (merged.stdout or "")).strip()
        sha = _git(["rev-parse", "HEAD"], worktree).stdout.strip()
        pushed = _git(["push", "origin", f"HEAD:refs/heads/{branch}"], worktree)
        if pushed.returncode != 0:
            return "rejected", (pushed.stderr or "").strip()
        return "pushed", sha
    finally:
        _git(["worktree", "remove", "--force", str(worktree)], repo_root)
        shutil.rmtree(worktree, ignore_errors=True)
        _git(["worktree", "prune"], repo_root)


def merge_default_branch_into_feature_branch(
    epic: EpicMeta, repo_root: Path, default_branch: str, dry_run: bool
) -> SyncAction | None:
    """Bring ``fb/<epic-slug>`` up to the default branch with a ``--no-ff`` merge commit.

    The merge is made on a detached worktree of ``origin/fb/<slug>`` as
    ``flywheel-loop[bot]`` (the ruleset's bypass actor) and pushed
    ``HEAD:refs/heads/fb/<slug>``; it only ever adds the default branch's tip,
    never rebases or force-pushes. Returns ``None`` (one debug line) when the
    branch already contains the default branch's tip. Otherwise one action:

    - ``fb_default_merged`` — ``{branch, merged_sha}``: the merge commit was
      pushed (``{branch, dry_run: True}`` under dry-run, which pushes nothing).
      Run unaffected.
    - ``fb_default_merge_conflict`` — ``{branch, paths}``: the merge conflicted;
      it is aborted, nothing is pushed, a ``::warning::`` names the epic and the
      paths, and the caller posts one Epic comment. A hold for the operator, not
      a sync defect: the run's exit code is unchanged.
    - ``fb_default_merge_failed`` — ``{branch, error}``: the push was refused
      (``! [remote rejected]``, auth/permission, or any rejection
      :func:`classify_push_rejection` does not recognise as stale), or git failed
      before the push. Annotated ``::error::``; the caller keeps going and the
      run fails at the end (see :func:`fb_default_merge_failures`).
    - ``fb_default_merge_stale`` — ``{branch, error}``: the push was rejected as
      stale (``(fetch first)`` / ``non-fast-forward``) twice — the branch moved
      under the first attempt and again under the one re-fetched retry. No
      annotation, no comment, run unaffected; the next run merges.
    - ``fb_default_merge_skipped`` — ``{branch, reason, error}``: the fetch (or
      the re-fetch before the retry) or the ancestry probe failed, so nothing
      was attempted. One ``::warning::`` naming the epic and git's stderr; run
      unaffected — a transient error is the next run's to retry.
    """
    branch = f"fb/{epic.slug}"
    rejection = ""
    for _attempt in range(2):
        fetched = _git(
            [
                "fetch",
                "--quiet",
                "origin",
                f"+refs/heads/{default_branch}:refs/remotes/origin/{default_branch}",
                f"+refs/heads/{branch}:refs/remotes/origin/{branch}",
            ],
            repo_root,
        )
        if fetched.returncode != 0:
            return _fb_default_merge_skipped(epic, branch, "fetch failed", fetched.stderr)
        probe = _git(
            ["merge-base", "--is-ancestor", f"origin/{default_branch}", f"origin/{branch}"],
            repo_root,
        )
        if probe.returncode == 0:
            logger.debug(
                "%s already contains %s's tip — nothing to merge.", branch, default_branch
            )
            return None
        if probe.returncode != 1:
            return _fb_default_merge_skipped(epic, branch, "ancestry probe failed", probe.stderr)
        if dry_run:
            logger.info(
                "[DRY RUN] Would merge %s into %s for epic '%s' and push it",
                default_branch,
                branch,
                epic.slug,
            )
            return SyncAction(
                action="fb_default_merged",
                slug=epic.slug,
                jira_key=epic.jira_key,
                details={"branch": branch, "dry_run": True},
            )
        outcome, detail = _merge_and_push(branch, default_branch, repo_root)
        if outcome == "pushed":
            logger.info("Merged %s into %s for epic '%s'", default_branch, branch, epic.slug)
            return SyncAction(
                action="fb_default_merged",
                slug=epic.slug,
                jira_key=epic.jira_key,
                details={"branch": branch, "merged_sha": detail},
            )
        if outcome == "conflict":
            emit_annotation(
                f"::warning::Default branch {default_branch} cannot be merged into {branch} "
                f"for epic '{epic.slug}' ({epic.jira_key}) — conflicts in: {', '.join(detail)}"
            )
            return SyncAction(
                action="fb_default_merge_conflict",
                slug=epic.slug,
                jira_key=epic.jira_key,
                details={"branch": branch, "paths": detail},
            )
        if outcome == "rejected" and classify_push_rejection(detail) == PUSH_REJECTION_STALE:
            rejection = detail
            logger.info("%s moved since the fetch for epic '%s'; retrying.", branch, epic.slug)
            continue
        emit_annotation(
            f"::error::Could not merge {default_branch} into {branch} for epic "
            f"'{epic.slug}' ({epic.jira_key}): the sync's push identity needs a bypass on "
            f"the ruleset governing fb/* branches. git said: {detail}"
        )
        return SyncAction(
            action="fb_default_merge_failed",
            slug=epic.slug,
            jira_key=epic.jira_key,
            details={"branch": branch, "error": detail},
        )
    logger.info(
        "%s moved again during the retry for epic '%s'; the next run merges.", branch, epic.slug
    )
    return SyncAction(
        action="fb_default_merge_stale",
        slug=epic.slug,
        jira_key=epic.jira_key,
        details={"branch": branch, "error": rejection},
    )


def _fb_default_merge_skipped(
    epic: EpicMeta, branch: str, reason: str, stderr: str | None, *, source: str = "git"
) -> SyncAction:
    error = (stderr or "").strip()
    emit_annotation(
        f"::warning::Not merging the default branch into {branch} for epic '{epic.slug}' "
        f"({epic.jira_key}) — {reason}. {source} said: {error}"
    )
    return SyncAction(
        action="fb_default_merge_skipped",
        slug=epic.slug,
        jira_key=epic.jira_key,
        details={"branch": branch, "reason": reason, "error": error},
    )


def fb_default_merge_failures(actions: list[SyncAction]) -> list[SyncAction]:
    """Return the run's refused default-branch merges into FBs; any one fails the run."""
    return [a for a in actions if a.action == "fb_default_merge_failed"]


def delete_feature_branch(
    epic: EpicMeta, repo_root: Path, dry_run: bool, expected_sha: str | None = None
) -> SyncAction:
    """Delete ``fb/<epic-slug>`` from origin at epic retirement.

    Pushed from the sync's checkout with the identity
    :func:`merge_default_branch_into_feature_branch` pushes with — the loop app,
    the ``fb/**`` ruleset's only bypass actor. Callers delete only a branch whose
    tip is an ancestor of the default branch, so nothing reviewed is lost. With
    *expected_sha* (the tip that check judged) the delete carries
    ``--force-with-lease``, so a branch that moved since the check is refused
    (``fb_delete_failed``) rather than deleted.

    - ``fb_deleted`` — ``{branch}``: the branch is gone from origin
      (``{branch, dry_run: True}`` under dry-run, which pushes nothing).
    - ``fb_delete_failed`` — ``{branch, error}``: the delete was refused
      (``! [remote rejected]``, auth). Annotated ``::warning::``; run
      unaffected — the branch is harmless to keep and the next run retries.
    """
    branch = f"fb/{epic.slug}"
    if dry_run:
        logger.info("[DRY RUN] Would delete %s for retired epic '%s'", branch, epic.slug)
        return SyncAction(
            action="fb_deleted",
            slug=epic.slug,
            jira_key=epic.jira_key,
            details={"branch": branch, "dry_run": True},
        )
    lease = [f"--force-with-lease=refs/heads/{branch}:{expected_sha}"] if expected_sha else []
    pushed = _git(["push", *lease, "origin", "--delete", branch], repo_root)
    if pushed.returncode != 0:
        error = (pushed.stderr or "").strip()
        emit_annotation(
            f"::warning::Could not delete {branch} for retired epic '{epic.slug}' "
            f"({epic.jira_key}); the branch is kept and the next run retries. git said: {error}"
        )
        return SyncAction(
            action="fb_delete_failed",
            slug=epic.slug,
            jira_key=epic.jira_key,
            details={"branch": branch, "error": error},
        )
    logger.info("Deleted %s for retired epic '%s'", branch, epic.slug)
    return SyncAction(
        action="fb_deleted",
        slug=epic.slug,
        jira_key=epic.jira_key,
        details={"branch": branch},
    )


def _retire_feature_branch(
    epic: EpicMeta, repo_root: Path, branch_probe: FeatureBranchProbe, dry_run: bool
) -> SyncAction | None:
    """Judge a terminal FB epic's branch once: delete it, warn on a squash, or skip.

    ``None`` when ``fb/<slug>`` is not on origin. Otherwise one action:
    ``fb_probe_failed`` (``{branch, error}``, ``::warning::``) when the ancestry
    probe could not answer — nothing is deleted or warned and the next run
    retries; ``fb_squash_merged`` (``{branch}``, ``::warning::``) when the tip is
    not an ancestor of the default branch — the closing PR was squash-merged and
    the branch is kept; else :func:`delete_feature_branch`. None of them changes
    the run's exit code.
    """
    branch = f"fb/{epic.slug}"
    if not branch_probe.branch_exists(branch):
        return None
    merged = branch_probe.ancestry(branch)
    default_branch = branch_probe.default_branch or "main"
    if merged is None:
        error = branch_probe.ancestry_error(branch)
        emit_annotation(
            f"::warning::Not judging {branch} for epic '{epic.slug}' ({epic.jira_key}) at "
            f"retirement — the ancestry probe failed; the next run retries. git said: {error}"
        )
        return SyncAction(
            action="fb_probe_failed",
            slug=epic.slug,
            jira_key=epic.jira_key,
            details={"branch": branch, "error": error},
        )
    if not merged:
        emit_annotation(
            f"::warning::{branch}: Epic {epic.jira_key} is terminal but the branch tip is not "
            f"an ancestor of {default_branch} — the closing PR was squash-merged; dependents "
            "release only by retirement, and the branch is kept (deleting it would lose the "
            "reviewed history)"
        )
        return SyncAction(
            action="fb_squash_merged",
            slug=epic.slug,
            jira_key=epic.jira_key,
            details={"branch": branch},
        )
    judged = _git(["rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}"], repo_root)
    tip = judged.stdout.strip() if judged.returncode == 0 else ""
    if not tip:
        error = (judged.stderr or "").strip() or f"refs/remotes/origin/{branch} did not resolve"
        emit_annotation(
            f"::warning::Not deleting {branch} for epic '{epic.slug}' ({epic.jira_key}) — the "
            f"judged tip could not be read; the next run retries. git said: {error}"
        )
        return SyncAction(
            action="fb_probe_failed",
            slug=epic.slug,
            jira_key=epic.jira_key,
            details={"branch": branch, "error": error},
        )
    return delete_feature_branch(epic, repo_root, dry_run, expected_sha=tip)


def _merge_default_into_epic_feature_branch(
    epic: EpicMeta,
    client: JiraClient,
    actions: list[SyncAction],
    repo_root: Path | None,
    branch_probe: FeatureBranchProbe | None,
    shape: JiraShape | None = None,
    status_index: StatusIndex | None = None,
) -> None:
    if not epic.feature_branch or epic.is_closed or repo_root is None:
        return
    branch = f"fb/{epic.slug}"
    # The directory tier lags Jira within a pass (the retirement sweep moves it
    # later), so a Jira-terminal Epic is skipped here before any git call.
    if shape is not None and epic.jira_key:
        terminal, error = _epic_is_terminal_in_jira(epic.jira_key, client, shape, status_index)
        if terminal is None:
            actions.append(
                _fb_default_merge_skipped(epic, branch, "status read failed", error, source="Jira")
            )
            return
        if terminal:
            logger.debug(
                "Not merging the default branch into %s: Epic %s is terminal in Jira.",
                branch,
                epic.jira_key,
            )
            return
    exists = (
        branch_probe.branch_exists(branch)
        if branch_probe is not None
        else remote_branch_exists(branch, repo_root)
    )
    if not exists:
        return
    default_branch = (
        branch_probe.default_branch if branch_probe is not None else None
    ) or default_branch_name(repo_root)
    action = merge_default_branch_into_feature_branch(
        epic, repo_root, default_branch, client.dry_run
    )
    if action is None:
        return
    actions.append(action)
    if action.action == "fb_default_merge_conflict" and epic.jira_key and not client.dry_run:
        _comment_fb_default_merge_conflict_once(
            epic.jira_key,
            fb_default_merge_conflict_comment(branch, action.details["paths"]),
            client,
        )


def _epic_is_terminal_in_jira(
    jira_key: str,
    client: JiraClient,
    shape: JiraShape,
    status_index: StatusIndex | None,
) -> tuple[bool | None, str]:
    """``(terminal, "")`` from the run's prefetch or one status read; ``(None, error)`` on failure.

    A dry-run index makes no read at all, so an unknown status there is "not
    terminal" rather than a failed read.
    """
    terminal_ids = {shape.status_done, shape.status_wont_do}
    try:
        if status_index is None:
            return client.get_issue_status(jira_key) in terminal_ids, ""
        # A key outside the prefetch takes status_of's live fallback read.
        status = status_index.status_of(jira_key)
    except Exception as exc:  # noqa: BLE001 - fail closed: a skipped merge costs one run
        return None, str(exc)
    if status is None:
        if client.dry_run:
            return False, ""
        return None, f"the status of {jira_key} could not be read"
    return status in terminal_ids, ""


def _comment_fb_default_merge_conflict_once(jira_key: str, text: str, client: JiraClient) -> None:
    """Post *text* on the Epic unless it is already the Epic's last comment."""
    try:
        comments = _issue_comment_bodies(client, jira_key)
    except Exception as exc:  # noqa: BLE001 - reporting must not abort the epic pass
        logger.warning(
            "Could not read comments on %s (%s); posting the conflict notice.", jira_key, exc
        )
        comments = []
    if comments and comments[-1] == text:
        return
    try:
        client.add_comment(jira_key, text)
    except Exception as exc:  # noqa: BLE001 - reporting must not abort the epic pass
        logger.warning("Could not post the FB conflict notice on %s: %s", jira_key, exc)


def log_closable_non_fb_epics(
    epic_index: dict[Path, EpicMeta],
    all_stories: dict[str, StoryMeta],
    shape: JiraShape,
    status_index: StatusIndex | None,
) -> None:
    """Log a closure notice for each open non-FB epic whose members are all Done.

    Informational only: the operator closes the Epic in Jira; the sync never
    transitions it and records no action. Canceled and waived stories are not
    members for this purpose.
    """
    if status_index is None:
        return
    for epic in epic_index.values():
        if epic.is_closed or epic.feature_branch or not epic.jira_key:
            continue
        members = [
            s
            for s in all_stories.values()
            if s.epic_slug == epic.slug and not s.is_canceled and not s.waived
        ]
        if not members:
            continue
        if all(
            s.jira_key and status_index.status_of(s.jira_key) == shape.status_done for s in members
        ):
            logger.info(
                "Epic %s (%s): every member story is Done — the Epic can be closed.",
                epic.jira_key,
                epic.slug,
            )


def create_dependency_links(
    story: StoryMeta,
    all_stories: dict[str, StoryMeta],
    client: JiraClient,
    actions: list[SyncAction],
    shape: JiraShape,
    existing_links: list[dict[str, Any]],
    *,
    jira_key: str | None = None,
    dep_slugs: list[str] | None = None,
    unresolved: list[str] | None = None,
) -> None:
    """Create the ``blocks`` link from each of *story*'s dependencies to it.

    *jira_key* defaults to ``story.jira_key`` (a dry-run create passes its
    placeholder). *dep_slugs* defaults to ``story.depends_on``. When
    *unresolved* is given, a slug with no key yet is appended there instead of
    warned about, so the caller can retry it once the run's keys are known.
    """
    blocked_key = jira_key or story.jira_key
    if not blocked_key:
        return
    for dep_slug in story.depends_on if dep_slugs is None else dep_slugs:
        dep_key = resolve_slug_to_key(dep_slug, all_stories)
        if not dep_key:
            if unresolved is not None:
                unresolved.append(dep_slug)
                continue
            logger.warning(
                "Dependency '%s' for story '%s' cannot be resolved "
                "to a Jira key — skipping link creation.",
                dep_slug,
                story.slug,
            )
            continue
        blocker_key = dep_key
        if _link_already_exists(existing_links, blocker_key, blocked_key, shape.link_type_blocks):
            logger.info(
                "Link already exists: %s blocks %s — skipping.",
                blocker_key,
                blocked_key,
            )
            continue
        actions.append(
            SyncAction(
                action="link",
                slug=story.slug,
                jira_key=blocked_key,
                details={
                    "blocker_key": blocker_key,
                    "blocked_key": blocked_key,
                },
            )
        )
        if not client.dry_run:
            client.create_issue_link(
                blocker_key,
                blocked_key,
                shape.link_type_blocks,
            )


def _link_already_exists(
    existing_links: list[dict[str, Any]],
    blocker_key: str,
    blocked_key: str,
    link_type_id: str,
) -> bool:
    """Check whether a dependency link already exists between two issues.

    Inspects the existing links on the blocked issue to determine if
    a link of the given type already connects the blocker and blocked
    issues in either direction.
    """
    for link in existing_links:
        link_type = link.get("type", {})
        if link_type.get("id") != link_type_id:
            continue
        inward_issue = link.get("inwardIssue", {})
        outward_issue = link.get("outwardIssue", {})
        if inward_issue.get("key") == blocker_key:
            return True
        if outward_issue.get("key") == blocker_key:
            return True
    return False


def jira_key_project(jira_key: str) -> str | None:
    """The project component of a Jira key (``SCRUM-69`` -> ``SCRUM``).

    ``None`` when the value is not key-shaped at all, which callers treat the
    same as a foreign key: the sync will not issue a remote call for a string it
    cannot even attribute to a project.
    """
    match = _JIRA_KEY_SHAPE_RE.match(jira_key.strip())
    return match.group(1) if match else None


def is_bound_project_key(jira_key: str | None, project_key: str) -> bool:
    """Whether *jira_key* is safe for this run to call Jira about.

    True for a null key (nothing to read; the story is a CREATE candidate) and
    for a key in the run's bound project. False for every foreign or malformed
    key — the historical `SCRUM-*` frontmatter a converted adopter still carries
    on its retired stories, which this run's project-scoped auth cannot read and
    which is not this project's ticket to touch.
    """
    if not jira_key:
        return True
    return jira_key_project(jira_key) == project_key.strip()


def foreign_key_skip_reason(jira_key: str, project_key: str) -> str:
    """The one-line reason logged and recorded for a foreign-keyed story."""
    if jira_key_project(jira_key) is None:
        return f"malformed jira key {jira_key!r}, bound project {project_key}"
    return f"foreign project key {jira_key}, bound project {project_key}"


def partition_bound_project_stories(
    stories: list[StoryMeta],
    project_key: str,
) -> tuple[list[StoryMeta], list[ForeignKeyedStory]]:
    """Split *stories* into the bound-project set and the foreign-keyed set.

    Pure — no logging, no actions, no network. Every remote-calling pass takes
    its input from the first element of the pair, so a foreign key can never
    reach Jira (see :func:`exclude_foreign_keyed_stories` for the run-level
    call that also logs and records the exclusions).
    """
    bound: list[StoryMeta] = []
    foreign: list[ForeignKeyedStory] = []
    for story in stories:
        if is_bound_project_key(story.jira_key, project_key):
            bound.append(story)
        else:
            key = story.jira_key or ""
            foreign.append(
                ForeignKeyedStory(
                    slug=story.slug,
                    jira_key=key,
                    path=story.path,
                    reason=foreign_key_skip_reason(key, project_key),
                )
            )
    return bound, foreign


def exclude_foreign_keyed_stories(
    stories: list[StoryMeta],
    project_key: str,
    actions: list[SyncAction] | None = None,
) -> tuple[list[StoryMeta], list[ForeignKeyedStory]]:
    """Drop foreign-keyed stories from a pass's input, logging each exactly once.

    The exclusion is recorded as a ``skipped`` action so the story still appears
    in the run's per-story accounting with its reason — an excluded story is
    never a silent one.
    """
    bound, foreign = partition_bound_project_stories(stories, project_key)
    for skip in foreign:
        logger.warning("skipped: %s (%s)", skip.reason, skip.path)
        if actions is not None:
            actions.append(
                SyncAction(
                    action=ACTION_SKIPPED,
                    slug=skip.slug,
                    jira_key=skip.jira_key,
                    details={"reason": skip.reason},
                )
            )
    return bound, foreign


def handle_stale_bound_key(
    story: StoryMeta,
    context: str,
    actions: list[SyncAction] | None = None,
    *,
    null_stale_keys: bool = False,
) -> None:
    """React to a 404 on a *bound-project* key: warn naming the story file.

    A 404 on a key this project owns means the ticket was deleted, archived, or
    is permission-scoped out of this run's auth. Either way the run continues.
    The frontmatter key is left exactly as it is unless the operator opted into
    ``--null-stale-keys``, because a read failure is not proof of deletion and
    silently clearing a key re-creates the ticket on the next pass.
    """
    logger.warning(
        "%s for %s returned 404 — the ticket is deleted/archived or outside this "
        "run's permissions. Story file: %s. Continuing.%s",
        context,
        story.jira_key,
        story.path,
        "" if null_stale_keys else " Key left as-is (pass --null-stale-keys to clear it).",
    )
    if not null_stale_keys:
        return
    clear_jira_key_in_frontmatter(story.path)
    stale_key = story.jira_key
    story.jira_key = None
    if actions is not None:
        actions.append(
            SyncAction(
                action="stale_key_nulled",
                slug=story.slug,
                jira_key=stale_key,
                details={"reason": "http_404_stale_key", "context": context},
            )
        )


def desired_dependency_links(
    story: StoryMeta,
    all_stories: dict[str, StoryMeta],
) -> set[str]:
    """Blocker keys the story's ``depends_on`` resolves to on ``main``.

    Shared by the CREATE and UPDATE paths so both compute the desired managed
    ("is blocked by") link set the same way. Slugs that do not resolve to a
    known ``jira_key`` are dropped from the set; callers that must react to an
    unresolved slug (the UPDATE path suppresses removals; the CREATE path logs)
    detect it separately via ``resolve_slug_to_key``.
    """
    keys: set[str] = set()
    for dep_slug in story.depends_on:
        dep_key = resolve_slug_to_key(dep_slug, all_stories)
        if dep_key:
            keys.add(dep_key)
    return keys


def prefetch_issue_links(
    client: JiraClient,
    target_stories: list[StoryMeta],
    actions: list[SyncAction] | None = None,
    *,
    null_stale_keys: bool = False,
) -> dict[str, list[tuple[str, str, str, str]]]:
    """Bulk-read managed-link state for the run's already-keyed target set.

    One issue GET per distinct ``jira_key``, performed once before the per-story
    reconcile loop — never a GET per story-pair (see followups.md § "Dep
    reconciliation skips unchanged stories — JQL-prefetch is the durable fix at
    scale"). Stories without a ``jira_key`` at entry (created/deduped mid-run)
    are skipped; their UPDATE-path reconciliation, if any, reads on demand.

    A 404 on a key is tolerated: the ticket is deleted/archived or outside this
    run's permissions, so the story is warned about **by file path** and treated
    as having no links rather than aborting the whole run one story into it. This
    is the crash surface a converted adopter's legacy keys used to hit before
    they were filtered out upstream, and the deleted-ticket surface that stays
    reachable for bound-project keys (METH-91).
    """
    prefetch: dict[str, list[tuple[str, str, str, str]]] = {}
    if client.dry_run:
        # Reads are not issued in dry-run (mirrors the CREATE path's
        # get_existing_links gating); the reconcile planner treats current
        # links as empty and plans adds only.
        return prefetch
    for story in target_stories:
        key = story.jira_key
        if key and key not in prefetch:
            try:
                prefetch[key] = client.get_issue_links(key)
            except requests.HTTPError as exc:
                if exc.response is None or exc.response.status_code != 404:
                    raise
                prefetch[key] = []
                handle_stale_bound_key(
                    story,
                    "Link prefetch",
                    actions,
                    null_stale_keys=null_stale_keys,
                )
    return prefetch


def reconcile_dependency_links_on_update(
    story: StoryMeta,
    all_stories: dict[str, StoryMeta],
    client: JiraClient,
    actions: list[SyncAction],
    shape: JiraShape,
    current_links: list[tuple[str, str, str, str]],
) -> None:
    """Converge an updated issue's managed dependency links to ``depends_on``.

    Adds missing managed ("is blocked by") links and removes stale ones the sync
    owns, leaving every other link untouched. A managed blocker of THIS story
    appears on the story's own links as a ``link_type_blocks`` link whose
    counterpart is the *inward* issue (mirrors the CREATE-path construction
    ``create_issue_link(blocker, blocked)`` — the story is the outward/blocked
    side, so its blocker is the inward counterpart). Direction is read from that
    structural position, never inferred from link-type name strings.

    Removal is gated: a link is deleted only when it is the managed type, its
    counterpart is an issue of this project, and that counterpart resolves to a
    story in the checkout. If any ``depends_on`` slug fails to resolve, removal
    is suppressed entirely for this story (add-only degradation) and a warning
    is logged — never delete on incomplete information.
    """
    story_key = story.jira_key
    if not story_key:
        return

    desired = desired_dependency_links(story, all_stories)
    unresolved = [
        dep_slug
        for dep_slug in story.depends_on
        if resolve_slug_to_key(dep_slug, all_stories) is None
    ]

    # This story's managed blockers = managed-type links whose counterpart is the
    # inward issue. Links where the counterpart is outward are cases where THIS
    # story blocks another; those are owned by that other story and left alone.
    managed_blocker_links: list[tuple[str, str]] = [
        (link_id, other_key)
        for (link_id, type_id, direction, other_key) in current_links
        if type_id == shape.link_type_blocks and direction == "inward"
    ]
    current_blockers = {other_key for _, other_key in managed_blocker_links}

    for blocker_key in sorted(desired - current_blockers):
        if client.dry_run:
            actions.append(
                SyncAction(
                    action="link_add_planned",
                    slug=story.slug,
                    jira_key=story_key,
                    details={"blocker_key": blocker_key, "blocked_key": story_key},
                )
            )
        else:
            client.create_issue_link(blocker_key, story_key, shape.link_type_blocks)
            actions.append(
                SyncAction(
                    action="link_added",
                    slug=story.slug,
                    jira_key=story_key,
                    details={"blocker_key": blocker_key, "blocked_key": story_key},
                )
            )

    if unresolved:
        logger.warning(
            "Dependency slug(s) %s for story '%s' could not be resolved to a "
            "Jira key — suppressing managed-link removal (add-only degradation). "
            "Links are never deleted on incomplete information.",
            unresolved,
            story.slug,
        )
        return

    known_story_keys = {s.jira_key for s in all_stories.values() if s.jira_key}
    for link_id, blocker_key in managed_blocker_links:
        if blocker_key in desired:
            continue
        same_project = blocker_key.split("-", 1)[0] == client.project_key
        resolves_to_story = blocker_key in known_story_keys
        if not (same_project and resolves_to_story):
            continue
        if client.dry_run:
            actions.append(
                SyncAction(
                    action="link_remove_planned",
                    slug=story.slug,
                    jira_key=story_key,
                    details={
                        "blocker_key": blocker_key,
                        "blocked_key": story_key,
                        "link_id": link_id,
                    },
                )
            )
        else:
            client.delete_issue_link(link_id)
            actions.append(
                SyncAction(
                    action="link_removed",
                    slug=story.slug,
                    jira_key=story_key,
                    details={
                        "blocker_key": blocker_key,
                        "blocked_key": story_key,
                        "link_id": link_id,
                    },
                )
            )


def sync_story(
    story: StoryMeta,
    all_stories: dict[str, StoryMeta],
    client: JiraClient,
    actions: list[SyncAction],
    shape: JiraShape,
    repo_url: str,
    repo_root: Path,
    stories_dir: Path,
    phase_regex: str,
    deferred_transitions: list[StoryMeta] | None = None,
    epic_key_by_slug: dict[str, str] | None = None,
    link_prefetch: dict[str, list[tuple[str, str, str, str]]] | None = None,
    playbook_macro: str | None = None,
    created_keys: set[str] | None = None,
    null_stale_keys: bool = False,
    dedupe_index: DedupeIndex | None = None,
    dedupe_strict: bool = False,
    dedupe_findings: list[DedupeFinding] | None = None,
    pending_links: list[tuple[StoryMeta, str, list[str]]] | None = None,
    feature_branch_labeled_keys: set[str] | None = None,
    story_points_by_estimate: Mapping[str, int] | None = None,
    projection_prefetch: Mapping[str, dict[str, Any]] | None = None,
) -> str | None:
    """Sync a single story to Jira. Returns the jira_key if created/updated.

    On UPDATE the ticket's fields are written only when they changed: when
    ``projection_prefetch`` holds the ticket's current fields and
    ``projection_differs`` finds no difference, the action is recorded as
    ``unchanged`` and no PUT is issued. A ticket with no prefetch row is PUT as
    before. Transitions, parent convergence and dependency-link reconciliation
    run either way.

    Transition application is *not* performed here — it is deferred to a
    second pass (see ``run_sync_passes``) so that story processing order
    cannot decide the outcome. When ``deferred_transitions`` is provided,
    every story that would previously have been transitioned inline is
    appended to it (preserving the pre-fix per-branch dry-run gating);
    the caller applies the transitions afterwards via ``apply_transition``.

    When ``epic_key_by_slug`` maps the story's enclosing (open) epic to its
    Jira Epic key, the story's issue-level ``parent`` is set on CREATE and
    converged on UPDATE. Stories with a frontmatter ``parent:`` (Subtasks) are
    excluded from epic parenting so the Subtask path is never conflated.

    On CREATE, a dependency whose key is not known yet is collected into
    ``pending_links`` (when provided) so ``run_sync_passes`` links it once every
    key in the run has propagated; without it the link is skipped with a warning.

    On UPDATE, a story no longer under an FB-shaped epic whose key is in
    ``feature_branch_labeled_keys`` has ``feature-branch`` removed.
    """
    epic_parent_key = _resolve_epic_parent_key(story, epic_key_by_slug)
    if story.is_canceled:
        if story.jira_key:
            actions.append(
                SyncAction(
                    action="cancel",
                    slug=story.slug,
                    jira_key=story.jira_key,
                    details={"transition": "Won't Do"},
                )
            )
            if not client.dry_run:
                client.transition_issue(story.jira_key, shape.transition_wont_do)
                client.add_comment(
                    story.jira_key,
                    "Story canceled: file renamed with underscore prefix. "
                    "See git history for details.",
                )
            return story.jira_key
        return None

    fields = build_jira_fields(
        story,
        shape,
        repo_url,
        repo_root,
        stories_dir,
        phase_regex,
        all_stories,
        playbook_macro,
        story_points_by_estimate=story_points_by_estimate,
    )

    if story.jira_key:
        # Update existing ticket
        update_fields = {k: v for k, v in fields.items() if k != "project" and k != "issuetype"}
        current = (projection_prefetch or {}).get(story.jira_key)
        unchanged = (
            not client.dry_run
            and current is not None
            and not projection_differs(
                update_fields, current, comma_set_fields=(shape.cf_requirement_ids,)
            )
        )
        actions.append(
            SyncAction(
                action=ACTION_UNCHANGED if unchanged else "update",
                slug=story.slug,
                jira_key=story.jira_key,
                details={} if unchanged else {"fields": update_fields},
            )
        )
        if unchanged:
            logger.info("%s: unchanged — no PUT", story.jira_key)
        elif not client.dry_run:
            try:
                client.update_issue(story.jira_key, update_fields)
            except requests.HTTPError as exc:
                # Stale-or-inaccessible-ticket guard: under --all sync mode the
                # script walks every story file, and any story whose jira_key
                # frontmatter references a ticket the current sync auth context
                # cannot edit (deleted, archived, or permission-scoped out)
                # would otherwise halt the entire sync run. Log loud, record a
                # skip action, and continue with remaining stories. Operator
                # investigates the named key separately — either restore
                # permissions, rotate auth, or clear the stale frontmatter.
                if exc.response is not None and exc.response.status_code == 404:
                    stale_key = story.jira_key
                    handle_stale_bound_key(
                        story,
                        "Issue update",
                        actions,
                        null_stale_keys=null_stale_keys,
                    )
                    actions.append(
                        SyncAction(
                            action="update_skipped",
                            slug=story.slug,
                            jira_key=stale_key,
                            details={
                                "reason": "http_404_not_accessible",
                                "remediation": "verify_permissions_or_clear_frontmatter",
                            },
                        )
                    )
                    # Don't attempt the transition either — same auth issue
                    # would just re-trip. Return the (stale) key so caller
                    # state stays consistent.
                    return stale_key
                status = exc.response.status_code if exc.response is not None else None
                if status is not None and 400 <= status < 500:
                    # Jira refused the projection itself (an oversize description,
                    # a rejected field value). The story file is canonical and
                    # untouched, so the cost is this one story: no transition, no
                    # dependency-link reconcile, frontmatter key kept, and the run
                    # fails at the end through rejected_update_failures.
                    logger.error(
                        "Story %s (%s): Jira rejected the issue update with HTTP %d — "
                        "skipping this story; the story file is unchanged",
                        story.slug,
                        story.jira_key,
                        status,
                    )
                    actions.append(
                        SyncAction(
                            action="update_skipped",
                            slug=story.slug,
                            jira_key=story.jira_key,
                            details={
                                "reason": REASON_HTTP_REJECTED.format(code=status),
                                "remediation": REMEDIATION_HTTP_REJECTED,
                            },
                        )
                    )
                    return story.jira_key
                raise

        # Converge the issue-level Epic parent to the directory-derived key.
        # set_issue_parent is dry-run-gated, so this records the action in both
        # modes and only issues the PUT live.
        if epic_parent_key:
            _record_parent_set(actions, story.slug, story.jira_key, epic_parent_key)
            client.set_issue_parent(story.jira_key, epic_parent_key)

        if (
            not story.epic_feature_branch
            and feature_branch_labeled_keys is not None
            and story.jira_key in feature_branch_labeled_keys
        ):
            actions.append(
                SyncAction(
                    action="label_removed",
                    slug=story.slug,
                    jira_key=story.jira_key,
                    details={"label": FEATURE_BRANCH_LABEL},
                )
            )
            client.remove_label(story.jira_key, FEATURE_BRANCH_LABEL)

        # Propagate this instance into all_stories so later-processed
        # stories whose depends_on references THIS story can resolve
        # via resolve_slug_to_key(). Same rationale as the create path:
        # target_stories and all_stories hold different StoryMeta
        # instances (target_stories is re-parsed from disk in main()).
        all_stories[story.slug] = story

        # Defer transition application to pass 2. This story took the update
        # path and is eligible; the pre-fix code transitioned it in both
        # dry-run and live mode (recording the action either way).
        if deferred_transitions is not None:
            deferred_transitions.append(story)

        # Converge managed dependency links to the current depends_on set.
        # Reads come from the run's bulk prefetch when available (one GET per
        # issue, before the loop); fall back to an on-demand read otherwise.
        # In dry-run no read is issued (current links treated as empty), so the
        # planner records adds only — matching the CREATE path's gating.
        current_links: list[tuple[str, str, str, str]] = []
        if not client.dry_run:
            prefetched = link_prefetch.get(story.jira_key) if link_prefetch is not None else None
            current_links = (
                prefetched if prefetched is not None else client.get_issue_links(story.jira_key)
            )
        reconcile_dependency_links_on_update(
            story, all_stories, client, actions, shape, current_links
        )

        return story.jira_key
    else:
        story_file_url = build_story_file_url(story, repo_url, repo_root)
        existing_key = client.search_by_story_file_url(story_file_url)
        if existing_key:
            logger.info(
                "Dedupe: found existing ticket %s for %s via JQL lookup",
                existing_key,
                story.slug,
            )
            story.jira_key = existing_key
            write_jira_key_to_frontmatter(story.path, existing_key)
            # Propagate the freshly-assigned key into all_stories so any
            # later-processed story whose depends_on references THIS story
            # can resolve via resolve_slug_to_key(). Same rationale as the
            # create path: target_stories and all_stories hold different
            # StoryMeta instances (target_stories is re-parsed from disk
            # in main()), so the mutation on story.jira_key above does not
            # reach the dict that dependency resolution consults.
            all_stories[story.slug] = story
            # Treat as update from here on
            update_fields = {
                k: v for k, v in fields.items() if k != "project" and k != "issuetype"
            }
            actions.append(
                SyncAction(
                    action="update",
                    slug=story.slug,
                    jira_key=existing_key,
                    details={"fields": update_fields, "dedupe": True},
                )
            )
            if not client.dry_run:
                client.update_issue(existing_key, update_fields)
                if epic_parent_key:
                    _record_parent_set(actions, story.slug, existing_key, epic_parent_key)
                    client.set_issue_parent(existing_key, epic_parent_key)
                # Defer transition application to pass 2. Mirrors the pre-fix
                # gating: the dedupe branch only transitioned in live mode.
                if deferred_transitions is not None:
                    deferred_transitions.append(story)
            return existing_key

        # Pre-create duplicate search (METH-114): a different-slug story whose
        # title matches an existing non-terminal issue. Runs after the story-file
        # URL dedupe above, so a story this run can bind to its own ticket never
        # reaches it, and before the create so strict mode can withhold the write.
        if dedupe_index is not None:
            candidates = dedupe_index.find_candidates(story)
            if candidates:
                emit_annotation(format_candidate_warning(story.slug, candidates))
                if dedupe_strict:
                    actions.append(
                        SyncAction(
                            action=ACTION_SKIPPED,
                            slug=story.slug,
                            details={
                                "reason": SKIP_REASON_DEDUPE,
                                "candidates": [f"{c.key} ({c.summary})" for c in candidates],
                            },
                        )
                    )
                    if dedupe_findings is not None:
                        dedupe_findings.append(
                            DedupeFinding(
                                slug=story.slug,
                                title=story.title,
                                candidates=tuple(candidates),
                            )
                        )
                    return None

        # Create new ticket. Set the issue-level Epic parent inline in the
        # CREATE payload (issuetype stays Story — the Subtask path is never
        # taken because epic parenting is skipped when story.parent is set).
        if epic_parent_key:
            fields["parent"] = {"key": epic_parent_key}
        actions.append(
            SyncAction(
                action="create",
                slug=story.slug,
                details={"fields": fields},
            )
        )
        jira_key: str | None = None
        if not client.dry_run:
            result = client.create_issue(fields)
            jira_key = result.get("key")
            if jira_key:
                story.jira_key = jira_key
                # Propagate the freshly-assigned key into all_stories so any
                # later-processed child story whose parent is THIS story can
                # resolve the parent reference via resolve_slug_to_key().
                # Without this, target_stories and all_stories hold different
                # StoryMeta instances (target_stories is re-parsed from disk
                # in main()), so the mutation on `story.jira_key` above does
                # not reach the dict the child lookup consults — and sub-task
                # creation 400s with "parent issue key or id not specified."
                all_stories[story.slug] = story
                # Record that this key was born routed this run (the routing
                # label is already in the CREATE payload via build_jira_fields),
                # so the pre-transition backstop skips a redundant label PUT.
                if created_keys is not None:
                    created_keys.add(jira_key)
                # Write key back to frontmatter
                write_jira_key_to_frontmatter(story.path, jira_key)
                logger.info("Created %s for %s", jira_key, story.slug)
        else:
            jira_key = f"DRY-RUN-{story.slug}"
            logger.info("[DRY RUN] Would create ticket for %s", story.slug)

        # The dedupe read is a snapshot taken before this run's creates, so a
        # later story in the same run would otherwise be matched against a Jira
        # that does not yet contain what was just created here.
        if dedupe_index is not None and jira_key:
            dedupe_index.record_created(jira_key, story.title)

        if epic_parent_key and jira_key:
            _record_parent_set(actions, story.slug, jira_key, epic_parent_key)

        # Defer transition application to pass 2. Mirrors the pre-fix gating:
        # a freshly created ticket was only transitioned in live mode.
        if jira_key and not client.dry_run and deferred_transitions is not None:
            deferred_transitions.append(story)

        if story.depends_on and jira_key:
            existing_links = client.get_existing_links(jira_key) if not client.dry_run else []
            unresolved: list[str] | None = [] if pending_links is not None else None
            create_dependency_links(
                story,
                all_stories,
                client,
                actions,
                shape,
                existing_links,
                jira_key=jira_key,
                unresolved=unresolved,
            )
            if pending_links is not None and unresolved:
                pending_links.append((story, jira_key, unresolved))

        return jira_key


def run_sync_passes(
    target_stories: list[StoryMeta],
    all_stories: dict[str, StoryMeta],
    client: JiraClient,
    actions: list[SyncAction],
    shape: JiraShape,
    repo_url: str,
    repo_root: Path,
    stories_dir: Path,
    phase_regex: str,
    service_account_id: str | None = None,
    epic_key_by_slug: dict[str, str] | None = None,
    playbook_macro: str | None = None,
    status_index: StatusIndex | None = None,
    project_key: str | None = None,
    null_stale_keys: bool = False,
    dedupe_index: DedupeIndex | None = None,
    dedupe_strict: bool = False,
    dedupe_findings: list[DedupeFinding] | None = None,
    branch_probe: FeatureBranchProbe | None = None,
    feature_branch_labeled_keys: set[str] | None = None,
    story_points_by_estimate: Mapping[str, int] | None = None,
) -> list[tuple[Path, str]]:
    """Two-pass sync over a target set (order-independent links and transitions).

    Pass 1 runs ``sync_story`` for every target story: create / update /
    dedupe, jira_key resolution + propagation into ``all_stories``, and
    frontmatter writeback. A created story's dependency links whose blocker has
    no key yet are collected into ``pending_links``; transitions are collected
    into ``deferred_transitions``. Pass 2 runs once every target key is
    resolved: it creates the pending links via ``create_dependency_links`` and
    applies the transitions via ``apply_transition``, so a dependent processed
    before its blocker still gets its link and sees the blocker's live status.

    Returns the ``(path, jira_key)`` writeback tuples, preserving the exact
    collection semantics of the previous single-loop implementation.
    """
    # Last line of defence for the foreign-key contract: whatever the caller
    # assembled, no pass below issues a remote call for a story whose key names
    # another project. main() filters the corpus up front, so on that path this
    # removes nothing and logs nothing.
    if project_key:
        target_stories, _foreign = exclude_foreign_keyed_stories(
            target_stories, project_key, actions
        )
    if status_index is not None:
        backfill_dependency_keys_from_index(
            all_stories,
            status_index,
            repo_url,
            repo_root,
            exclude={story.slug for story in target_stories},
        )

    deferred_transitions: list[StoryMeta] = []
    pending_links: list[tuple[StoryMeta, str, list[str]]] = []
    writeback_paths: list[tuple[Path, str]] = []
    # Keys created during pass 1 are born routed (label in the CREATE payload),
    # so pass 2's pre-transition backstop skips a redundant label PUT for them.
    created_keys: set[str] = set()

    # Bulk-read managed link state once for the already-keyed target set, so the
    # UPDATE-path reconcile below never issues a per-story-pair GET.
    link_prefetch = prefetch_issue_links(
        client, target_stories, actions, null_stale_keys=null_stale_keys
    )

    if client.dry_run:
        logger.info(
            "[DRY RUN] No projection prefetch: every keyed ticket is reported as updated, "
            "including those a live run would count as unchanged."
        )

    # Pass 1 — resolve every key; do not transition.
    for story in target_stories:
        jira_key = sync_story(
            story,
            all_stories,
            client,
            actions,
            shape,
            repo_url,
            repo_root,
            stories_dir,
            phase_regex,
            deferred_transitions=deferred_transitions,
            epic_key_by_slug=epic_key_by_slug,
            link_prefetch=link_prefetch,
            projection_prefetch=status_index.projections if status_index is not None else None,
            playbook_macro=playbook_macro,
            created_keys=created_keys,
            null_stale_keys=null_stale_keys,
            dedupe_index=dedupe_index,
            dedupe_strict=dedupe_strict,
            dedupe_findings=dedupe_findings,
            pending_links=pending_links,
            feature_branch_labeled_keys=feature_branch_labeled_keys,
            story_points_by_estimate=story_points_by_estimate,
        )
        if jira_key and not story.is_canceled:
            original = all_stories.get(story.slug)
            if original and original.jira_key is None and jira_key:
                writeback_paths.append((story.path, jira_key))

    # Pass 2 — every target key is now in all_stories; create the links pass 1
    # could not resolve, then evaluate + apply transitions for the whole set.
    # Independent of pass-1 ordering.
    for story, key, dep_slugs in pending_links:
        existing_links = client.get_existing_links(key) if not client.dry_run else []
        create_dependency_links(
            story,
            all_stories,
            client,
            actions,
            shape,
            existing_links,
            jira_key=key,
            dep_slugs=dep_slugs,
        )

    for story in deferred_transitions:
        apply_transition(
            story,
            all_stories,
            client,
            actions,
            shape,
            service_account_id,
            playbook_macro,
            born_routed=bool(story.jira_key and story.jira_key in created_keys),
            status_index=status_index,
            branch_probe=branch_probe,
        )

    return writeback_paths


def reconcile_waiting_set(
    all_stories: dict[str, StoryMeta],
    client: JiraClient,
    actions: list[SyncAction],
    shape: JiraShape,
    repo_url: str,
    repo_root: Path,
    service_account_id: str | None = None,
    playbook_macro: str | None = None,
    status_index: StatusIndex | None = None,
    branch_probe: FeatureBranchProbe | None = None,
) -> None:
    """Cross-run safety net: promote stranded Waiting dependents.

    After target-set processing, JQL-query the project's Waiting issues that
    carry a Story File field and, for each, resolve the story back from the
    checkout and walk its ``depends_on`` against live blocker statuses. When all
    blockers are Done (and, with a *branch_probe*, no ``fb_branch_missing`` /
    ``dep_on_unmerged_fb`` hold applies — see :func:`feature_branch_hold_reason`),
    transition the issue to Ready-for-AI-agent
    (``reconcile_promoted``); otherwise hold it (``reconcile_held``) with a
    machine-readable reason and issue no transition.

    Design invariants (see the story AC):
    - Only ever issues ``shape.transition_ready_for_agent``, and only for keys
      the search returned (which are Waiting by construction). Never demotes,
      never issues ``transition_waiting`` / ``transition_to_do``, never touches
      protected statuses.
    - Never raises for a single unresolvable issue — an unmatched Story File URL
      or a frontmatter ``jira_key`` that disagrees with the search result is
      logged and held, not errored.
    - In a shared Jira project, an issue whose non-empty Story File URL is not
      under this repo's ``repo_url`` prefix is *foreign* — owned by another
      repo's sync — and is skipped silently (debug log only, no ``SyncAction``,
      no warning). An absent/empty URL is not foreign and is still held.
    - In dry-run the JQL is logged and a single ``reconcile_skipped`` action is
      recorded (``_post`` is dry-run-gated, so no live read is possible).
    """
    if status_index is not None:
        backfill_dependency_keys_from_index(all_stories, status_index, repo_url, repo_root)

    if client.dry_run:
        jql = (
            f"project = {client.project_key} "
            f'AND status = "{shape.status_waiting}" '
            f"AND {shape.cf_story_file} IS NOT EMPTY"
        )
        logger.info("[DRY RUN] Reconcile sweep would query Waiting set: %s", jql)
        actions.append(
            SyncAction(
                action="reconcile_skipped",
                slug="",
                details={"reason": "dry_run", "jql": jql},
            )
        )
        return

    waiting_issues = client.search_waiting_issues_with_story_file(
        max_results=RECONCILE_WAITING_SET_MAX
    )

    # Reverse map: story-file URL -> StoryMeta, built from the just-synced
    # all_stories (freshest jira_keys, per the 0.5.3 in-run propagation).
    url_to_story: dict[str, StoryMeta] = {
        build_story_file_url(story, repo_url, repo_root): story for story in all_stories.values()
    }

    # Foreign-URL prefix for the ownership predicate. In a shared Jira project
    # the project-wide JQL fetches other repos' Waiting issues too; an issue's
    # Story File URL is its ownership stamp. Byte-prefix comparison is correct
    # because the sync wrote these URLs itself — no lowercasing/canonicalization.
    owned_prefix = repo_url.rstrip("/") + "/"

    promoted = 0
    held = 0
    foreign = 0

    def _hold(slug: str, issue_key: str, reason: str, **extra: Any) -> None:
        nonlocal held
        held += 1
        details: dict[str, Any] = {"reason": reason}
        details.update(extra)
        actions.append(
            SyncAction(
                action="reconcile_held",
                slug=slug,
                jira_key=issue_key,
                details=details,
            )
        )

    for issue_key, story_file_url in waiting_issues:
        # Foreign issue: a non-empty Story File URL that is not under this repo's
        # prefix belongs to another repo sharing the Jira project. The owning
        # repo's sync is responsible for it; this repo has no basis to judge it,
        # so skip silently (debug only, no SyncAction, no warning). An absent or
        # empty URL is NOT foreign — it falls through to the story_file_not_found
        # hold below, exactly as before.
        if story_file_url and not story_file_url.startswith(owned_prefix):
            foreign += 1
            logger.debug(
                "Reconcile: skipping foreign Waiting issue %s — Story File URL %r "
                "is not under this repo's prefix %r.",
                issue_key,
                story_file_url,
                owned_prefix,
            )
            continue

        story = url_to_story.get(story_file_url) if story_file_url else None
        if story is None:
            logger.warning(
                "Reconcile: Waiting issue %s has Story File URL %r that matches "
                "no story in the checkout — holding, not transitioning.",
                issue_key,
                story_file_url,
            )
            _hold("", issue_key, "story_file_not_found", story_file_url=story_file_url)
            continue

        if story.jira_key and story.jira_key != issue_key:
            logger.warning(
                "Reconcile: Waiting issue %s disagrees with story %r frontmatter "
                "jira_key %s (Story File URL %r) — holding, not transitioning.",
                issue_key,
                story.slug,
                story.jira_key,
                story_file_url,
            )
            _hold(story.slug, issue_key, "key_mismatch", story_file_url=story_file_url)
            continue

        if "manual-gate" in story.labels:
            # manual-gate stays under human control; the sweep must never issue
            # To Do (determine_transition's manual-gate branch) — hold in place.
            _hold(story.slug, issue_key, "manual_gate")
            continue

        hold_reason: str | None = None
        for dep_slug in story.depends_on:
            dep_key = resolve_slug_to_key(dep_slug, all_stories)
            if not dep_key:
                hold_reason = f"dep_unresolved:{dep_slug}"
                break
            dep_status = (
                status_index.status_of(dep_key)
                if status_index is not None
                else client.get_issue_status(dep_key)
            )
            if dep_status != shape.status_done:
                hold_reason = f"dep_not_done:{dep_slug}"
                break

        if hold_reason is None and branch_probe is not None:
            hold_reason = feature_branch_hold_reason(story, all_stories, branch_probe)

        if hold_reason is not None:
            _hold(story.slug, issue_key, hold_reason)
            continue

        # Pre-transition backstop: a Waiting issue predates this run, so the
        # routing label must be ensured before it lands in Ready-for-AI-agent.
        # These are never born-routed (not created by this run).
        promote_action = SyncAction(
            action="reconcile_promoted",
            slug=story.slug,
            jira_key=issue_key,
            details={"transition_id": shape.transition_ready_for_agent},
        )
        ensure_routing_label(client, issue_key, playbook_macro, promote_action)
        # Transition first, then record — so a failed transition never leaves a
        # reconcile_promoted action claiming a promotion that did not happen.
        client.transition_issue(issue_key, shape.transition_ready_for_agent)
        actions.append(promote_action)
        apply_assignee_policy(
            client,
            issue_key,
            STATUS_NAME_READY_FOR_AGENT,
            shape,
            service_account_id,
            promote_action,
        )
        promoted += 1

    logger.info(
        "Reconcile sweep: %d promoted, %d held, %d foreign skipped",
        promoted,
        held,
        foreign,
    )


def detect_dual_ticket_orphans(
    all_stories: dict[str, StoryMeta],
    shape: JiraShape,
    repo_url: str,
    repo_root: Path,
    status_index: StatusIndex,
    project_key: str,
) -> list[OrphanTicket]:
    """Find duplicate tickets pointing at a story that names a different canonical key.

    A Devin session that files its own tracking ticket for a story which already carries
    a ``jira_key:`` leaves two tickets on one story (followups.md § "Auto-retire
    dual-ticket orphans (sync + Devin session collision)"). The story file's
    ``jira_key`` is authoritative, so the *other* ticket is the orphan.

    The only evidence used is the Story File URL the sync itself wrote — never a
    summary/title similarity heuristic. A ticket qualifies only when all of these hold:

    - its Story File URL is non-empty and under this repo's URL prefix (a foreign URL
      belongs to another repo sharing the project);
    - that URL resolves to a story in this checkout;
    - the story carries a ``jira_key`` naming a *different* ticket (no key = no proof of
      which ticket is canonical, so nothing is retired);
    - the ticket is not itself the canonical key of any story in the corpus;
    - the ticket is in this project and not already terminal.

    A ticket with no Story File URL — the shape a hand-filed ticket has — can never
    qualify, which is what keeps human tickets out of the sweep.
    """
    if not shape.cf_story_file:
        logger.warning(
            "Orphan sweep: project has no Story File field, so no sync-owned linkage "
            "exists to prove duplicates by — skipping detection entirely."
        )
        return []

    owned_prefix = repo_url.rstrip("/") + "/"
    url_to_story: dict[str, StoryMeta] = {
        build_story_file_url(story, repo_url, repo_root): story for story in all_stories.values()
    }
    canonical_keys = {story.jira_key for story in all_stories.values() if story.jira_key}
    terminal_status_ids = frozenset({shape.status_done, shape.status_wont_do})

    orphans: list[OrphanTicket] = []
    for issue_key, story_file_url in sorted(status_index.story_file_urls.items()):
        if not story_file_url or not story_file_url.startswith(owned_prefix):
            continue
        story = url_to_story.get(story_file_url)
        if story is None or not story.jira_key or story.jira_key == issue_key:
            continue
        if issue_key in canonical_keys:
            # Some other story claims this ticket as canonical — two stories pointing
            # at overlapping tickets is an operator problem, not a duplicate to retire.
            logger.warning(
                "Orphan sweep: %s links to story %r whose jira_key is %s, but %s is "
                "the canonical key of another story — leaving it alone.",
                issue_key,
                story.slug,
                story.jira_key,
                issue_key,
            )
            continue
        if issue_key.split("-", 1)[0] != project_key:
            continue
        if status_index.status_of(issue_key) in terminal_status_ids:
            continue
        orphans.append(
            OrphanTicket(
                duplicate_key=issue_key,
                canonical_key=story.jira_key,
                slug=story.slug,
                story_file_url=story_file_url,
            )
        )
    return orphans


def retire_dual_ticket_orphans(
    all_stories: dict[str, StoryMeta],
    client: JiraClient,
    actions: list[SyncAction],
    shape: JiraShape,
    repo_url: str,
    repo_root: Path,
    status_index: StatusIndex,
) -> None:
    """Retire the orphans :func:`detect_dual_ticket_orphans` proves, or log them.

    Live mode transitions each orphan to Won't Do and comments naming the canonical key
    (``orphan_retired``). Dry-run records the detection only (``orphan_detected``) and
    issues nothing, so an operator can see exactly which tickets the live path would
    touch before it touches them. Won't Do carries the ``no_change`` assignee policy, so
    the orphan's assignee is never rewritten.

    A failure on one orphan is logged and recorded, never raised: this sweep is a
    janitor, and it must not fail a sync run that otherwise succeeded.
    """
    orphans = detect_dual_ticket_orphans(
        all_stories,
        shape,
        repo_url,
        repo_root,
        status_index,
        client.project_key,
    )
    for orphan in orphans:
        details: dict[str, Any] = {
            "canonical_key": orphan.canonical_key,
            "story_file_url": orphan.story_file_url,
        }
        if client.dry_run:
            logger.info(
                "[DRY RUN] Orphan sweep: %s duplicates story %r (canonical %s) — would "
                "transition it to Won't Do with a comment naming the canonical ticket.",
                orphan.duplicate_key,
                orphan.slug,
                orphan.canonical_key,
            )
            actions.append(
                SyncAction(
                    action="orphan_detected",
                    slug=orphan.slug,
                    jira_key=orphan.duplicate_key,
                    details={**details, "reason": "dry_run"},
                )
            )
            continue

        logger.info(
            "Orphan sweep: retiring %s — its Story File URL points at story %r whose "
            "canonical ticket is %s.",
            orphan.duplicate_key,
            orphan.slug,
            orphan.canonical_key,
        )
        try:
            client.transition_issue(orphan.duplicate_key, shape.transition_wont_do)
            client.add_comment(
                orphan.duplicate_key,
                "Retired as a duplicate by the story sync: this ticket's Story File "
                f"link points at a story whose canonical ticket is {orphan.canonical_key}. "
                "Track the work there.",
            )
        except Exception as exc:  # noqa: BLE001 - the sweep must never fail the sync
            logger.warning(
                "Orphan sweep: could not retire %s (canonical %s): %s.",
                orphan.duplicate_key,
                orphan.canonical_key,
                exc,
            )
            actions.append(
                SyncAction(
                    action="orphan_retire_failed",
                    slug=orphan.slug,
                    jira_key=orphan.duplicate_key,
                    details={**details, "error": str(exc)},
                )
            )
            continue
        actions.append(
            SyncAction(
                action="orphan_retired",
                slug=orphan.slug,
                jira_key=orphan.duplicate_key,
                details={**details, "transition_id": shape.transition_wont_do},
            )
        )


def sort_stories_for_processing(stories: list[StoryMeta]) -> list[StoryMeta]:
    """Sort stories so parents are processed before their children.

    Returns a new list with parent stories (parent is None) first,
    then children grouped by parent slug. Within each group the
    original relative order is preserved.
    """
    parents: list[StoryMeta] = []
    children: list[StoryMeta] = []
    for story in stories:
        if story.parent is None:
            parents.append(story)
        else:
            children.append(story)
    return parents + children


def load_all_stories(
    stories_dir: Path, *, outline_paths: set[Path] | None = None
) -> dict[str, StoryMeta]:
    """Load finished stories for Jira sync and return a slug -> StoryMeta mapping.

    Outlines stay out of the corpus; their paths are collected for reporting
    when ``outline_paths`` is provided. Finished stories load regardless of their
    enclosing epic's status — closed epics load read-only, not excluded —
    and each ``StoryMeta`` is tagged with
    its ``epic_slug`` / ``epic_closed``. Target-set exclusion of closed-epic
    stories happens later, at target resolution (see
    :func:`select_open_epic_targets`); the full corpus returned here keeps the
    reconcile reverse-map and ``resolve_slug_to_key`` able to see every finished story.
    """
    epic_index = discover_epics(stories_dir)
    stories: dict[str, StoryMeta] = {}
    for path in get_all_story_files(stories_dir):
        try:
            story = parse_story_file(path)
            if story.has_authoring_stage:
                if outline_paths is not None:
                    outline_paths.add(path)
                continue
            tag_story_with_epic(story, epic_index)
            # Use the non-canceled slug for lookup
            slug = story.slug
            stories[slug] = story
        except Exception:
            logger.warning("Failed to parse story file: %s", path, exc_info=True)
    return stories


def select_open_epic_targets(
    target_stories: list[StoryMeta],
    epic_index: dict[Path, EpicMeta],
) -> list[StoryMeta]:
    """Return the target subset that is not gated behind a closed epic.

    Tags each target story with its enclosing epic and drops those whose epic
    is closed, so no CREATE/UPDATE/transition/link action is ever generated for
    a closed-epic story. Flat layouts (``epic_slug=None``) and open-epic stories
    are returned unchanged. Applies to both ``--all`` and ``--since-ref`` modes,
    since both resolve their target files through this filter.
    """
    selected: list[StoryMeta] = []
    for story in target_stories:
        tag_story_with_epic(story, epic_index)
        if story.epic_closed:
            logger.info(
                "Excluding closed-epic story from target set (read-only): %s (epic: %s)",
                story.slug,
                story.epic_slug,
            )
            continue
        selected.append(story)
    return selected


def validate_closing_invariants(
    all_stories: dict[str, StoryMeta],
    client: JiraClient,
    shape: JiraShape,
    status_index: StatusIndex | None = None,
) -> tuple[list[str], list[str]]:
    """Check the epic-closing invariants against live Jira status.

    Returns ``(errors, warnings)``:

    - **error** — a closed epic contains a story whose Jira status is not Done
      and which does not carry ``waived: true`` frontmatter. Closing an epic
      requires every story Done or explicitly waived.
    - **warning** — an open-epic (or flat) story depends on a not-Done story of
      a closed epic. Legal (cross-epic deps into closed epics are normal) but
      worth surfacing.

    Status reads are cached per Jira key, so the pass is O(stories) rather than
    O(dependency-pairs).
    """
    errors: list[str] = []
    warnings: list[str] = []

    status_cache: dict[str, str] = {}

    def status_of(story: StoryMeta) -> str | None:
        if not story.jira_key:
            return None
        if status_index is not None:
            return status_index.status_of(story.jira_key)
        if story.jira_key not in status_cache:
            status_cache[story.jira_key] = client.get_issue_status(story.jira_key)
        return status_cache[story.jira_key]

    # Error pass: every non-waived story under a closed epic must be Done.
    for story in all_stories.values():
        if not story.epic_closed:
            continue
        if story.waived:
            continue
        status = status_of(story)
        if status != shape.status_done:
            errors.append(
                f"closed epic '{story.epic_slug}' contains non-Done, non-waived "
                f"story '{story.slug}' (jira_key={story.jira_key}, status={status})"
            )

    # Warning pass: open/flat story depending on a not-Done closed-epic story.
    for story in all_stories.values():
        if story.epic_closed:
            continue
        for dep_slug in story.depends_on:
            dep = all_stories.get(dep_slug)
            if dep is None or not dep.epic_closed:
                continue
            if status_of(dep) != shape.status_done:
                warnings.append(
                    f"open-epic story '{story.slug}' depends on non-Done story "
                    f"'{dep_slug}' of closing epic '{dep.epic_slug}'"
                )

    return errors, warnings


def sweep_epic_done_moves(
    epic_index: dict[Path, EpicMeta],
    all_stories: dict[str, StoryMeta],
    client: JiraClient,
    shape: JiraShape,
    stories_dir: Path,
    repo_root: Path,
    *,
    dry_run: bool = False,
    status_index: StatusIndex | None = None,
    actions: list[SyncAction] | None = None,
    branch_probe: FeatureBranchProbe | None = None,
) -> list[str]:
    """Retire epics whose Jira Epic is terminal into ``done/<epic-slug>/``.

    The sync owns the epic-directory move (METH-68): it is the component that
    already reads live epic and member statuses and already stages marker
    renames through the writeback, so the directory rename rides the same
    writeback commit and the next pass heals the Epic's Story File URL.

    An epic is retired when its Jira Epic sits in a terminal status and its
    directory is not already in the ``done/`` tier — Jira is the sole surface
    where closure is declared, and this move is what records it in the repo.
    Member stories are checked one more time here — the straggler guard is
    defense for the locked epic-close rule, so a non-terminal member refuses the
    rename with an error naming the stragglers rather than moving a half-finished
    epic.

    *epic_index* is the mapping :func:`discover_epics` returns: its keys are the
    **epic directories** (the marker's parent), not the marker files. The
    directory is the move source, so it is read straight off the key — deriving
    it again resolved every epic to the stories root (METH-72).

    An FB-shaped epic's ``fb/<slug>`` is judged right after its directory moves
    (see :func:`_retire_feature_branch`): deleted when its tip is an ancestor of
    the default branch, kept with an ``fb_squash_merged`` warning when it is not,
    skipped with ``fb_probe_failed`` when git cannot say. A done-tier FB epic
    whose branch is still on origin gets the same check, which is how a failed
    probe or a refused delete is retried by the next run. The action lands in
    *actions*; the run's exit code is never affected.

    Returns the refusal messages; an empty list means every closed epic either
    moved or had nothing to do.
    """
    refusals: list[str] = []
    if not epic_index:
        return refusals

    terminal_status_ids = frozenset({shape.status_done, shape.status_wont_do})
    status_cache: dict[str, str] = {}

    def is_terminal(jira_key: str) -> bool | None:
        if status_index is not None:
            status = status_index.status_of(jira_key)
            return None if status is None else status in terminal_status_ids
        if jira_key not in status_cache:
            try:
                status_cache[jira_key] = client.get_issue_status(jira_key)
            except requests.RequestException as exc:
                logger.warning("Could not read Jira status for %s: %s", jira_key, exc)
                return None
        return status_cache[jira_key] in terminal_status_ids

    probe = branch_probe if branch_probe is not None else FeatureBranchProbe(repo_root)

    def retire_branch(epic: EpicMeta) -> None:
        action = _retire_feature_branch(epic, repo_root, probe, dry_run)
        if action is not None and actions is not None:
            actions.append(action)

    for epic_dir, epic in sorted(epic_index.items()):
        if is_in_done_tier(epic_dir, stories_dir):
            if epic.feature_branch and epic.jira_key and is_terminal(epic.jira_key) is True:
                retire_branch(epic)
            continue
        if not epic.jira_key:
            logger.debug(
                "Not retiring epic '%s': no jira_key yet (writeback pending).",
                epic.slug,
            )
            continue
        if is_terminal(epic.jira_key) is not True:
            logger.debug(
                "Not retiring epic '%s' (%s): its Jira Epic is not terminal yet.",
                epic.slug,
                epic.jira_key,
            )
            continue
        # A waived story is an explicit operator decision that the story will
        # not be completed, so it does not hold the epic open.
        members = [
            (story.slug, story.jira_key)
            for story in all_stories.values()
            if story.epic_slug == epic.slug and not story.waived
        ]
        try:
            move_epic_dir_to_done(
                epic_dir,
                stories_dir,
                members,
                is_terminal,
                repo_root=repo_root,
                dry_run=dry_run,
            )
        except DoneMoveRefused as exc:
            logger.error("Epic done-tier move refused: %s", exc)
            refusals.append(str(exc))
            continue
        if epic.feature_branch:
            retire_branch(epic)
    return refusals


_RECONCILE_ACTIONS = frozenset({"reconcile_promoted", "reconcile_held", "reconcile_skipped"})

# Skip reasons the accounting assigns to stories the run deliberately left
# alone. Each is an *explicit* reason: a null-keyed story carrying one of these
# is a documented non-create, not a silent omission, so it does not fail
# mode=all (see build_story_accounting / uncreated_null_key_failures).
SKIP_REASON_CANCELED = "canceled story (file renamed with a leading underscore)"
SKIP_REASON_CLOSED_EPIC = "story sits in a closed epic (read-only)"
SKIP_REASON_OUT_OF_WINDOW = "not in the since-ref diff window"
SKIP_REASON_RESURRECTION = "done/-tier twin is already filed (create refused, run fails)"
SKIP_REASON_DEDUPE = "duplicate candidate in Jira (create withheld by dedupe_strict, run fails)"

#: Stated reason for a target-set story file whose frontmatter does not parse. It
#: has no StoryOutcome (it never became a StoryMeta), so it is not one of the
#: explicit skip reasons above; the CLI's end-of-run error block renders it.
SKIP_REASON_PARSE_FAILED = "story file could not be parsed (skipped, run fails)"

#: Skip reason for an UPDATE Jira refused with a non-404 4xx, and the matcher the
#: CLI's exit code reads it back with.
REASON_HTTP_REJECTED = "http_{code}_rejected"
REASON_HTTP_REJECTED_RE = re.compile(r"http_4\d\d_rejected")
REMEDIATION_HTTP_REJECTED = "see the logged Jira error body; the story file is unchanged"


def build_story_accounting(
    discovered: dict[str, StoryMeta],
    target_slugs: set[str],
    actions: list[SyncAction],
    foreign: list[ForeignKeyedStory] | None = None,
    *,
    all_mode: bool,
) -> list[StoryOutcome]:
    """Assign every discovered story exactly one accounting category.

    ``discovered`` is the whole story corpus this run walked (foreign-keyed
    stories included — they are discovered, merely not synced), ``target_slugs``
    the subset the run actually processed, and ``actions`` the run's recorded
    plan. Categories are resolved per story: recorded create/update actions win,
    then the explicit skip reasons, then ``unchanged`` for a processed story the
    run had nothing to do about.

    In since-ref mode the stories outside the diff window are accounted for as
    an explicit ``skipped`` — the whole point of METH-91 is that "the window
    didn't cover it" is a *stated* outcome rather than an absence.
    """
    by_slug: dict[str, SyncAction] = {}
    for action in actions:
        if action.action in ("create", "update", ACTION_UNCHANGED):
            # A dedupe-to-update after a create attempt keeps the later action;
            # both describe the same story and the last one is what happened.
            by_slug[action.slug] = action
        elif action.action in ("update_skipped", ACTION_SKIPPED) and action.slug not in by_slug:
            by_slug[action.slug] = action

    foreign_reasons = {f.slug: f.reason for f in (foreign or [])}

    outcomes: list[StoryOutcome] = []
    for slug, story in sorted(discovered.items()):
        reason = foreign_reasons.get(slug)
        if reason:
            outcomes.append(
                StoryOutcome(
                    slug=slug,
                    path=story.path,
                    category=ACTION_SKIPPED,
                    jira_key=story.jira_key,
                    reason=reason,
                )
            )
            continue

        recorded = by_slug.get(slug)
        if recorded is not None and recorded.action == "create":
            outcomes.append(
                StoryOutcome(
                    slug=slug,
                    path=story.path,
                    category=ACTION_CREATED,
                    jira_key=recorded.jira_key or story.jira_key,
                )
            )
            continue
        if recorded is not None and recorded.action == "update":
            outcomes.append(
                StoryOutcome(
                    slug=slug,
                    path=story.path,
                    category=ACTION_UPDATED,
                    jira_key=recorded.jira_key or story.jira_key,
                )
            )
            continue
        if recorded is not None and recorded.action == ACTION_UNCHANGED:
            outcomes.append(
                StoryOutcome(
                    slug=slug,
                    path=story.path,
                    category=ACTION_UNCHANGED,
                    jira_key=recorded.jira_key or story.jira_key,
                )
            )
            continue
        if recorded is not None:
            outcomes.append(
                StoryOutcome(
                    slug=slug,
                    path=story.path,
                    category=ACTION_SKIPPED,
                    jira_key=recorded.jira_key or story.jira_key,
                    reason=str(recorded.details.get("reason", "skipped by the sync")),
                )
            )
            continue

        if story.is_canceled:
            skip_reason = SKIP_REASON_CANCELED
        elif slug not in target_slugs:
            skip_reason = SKIP_REASON_CLOSED_EPIC if all_mode else SKIP_REASON_OUT_OF_WINDOW
        else:
            outcomes.append(
                StoryOutcome(
                    slug=slug,
                    path=story.path,
                    category=ACTION_UNCHANGED,
                    jira_key=story.jira_key,
                )
            )
            continue
        outcomes.append(
            StoryOutcome(
                slug=slug,
                path=story.path,
                category=ACTION_SKIPPED,
                jira_key=story.jira_key,
                reason=skip_reason,
            )
        )
    return outcomes


def accounting_summary_line(outcomes: list[StoryOutcome]) -> str:
    """The run's one-line category totals over every discovered story."""
    totals = {category: 0 for category in ACCOUNTING_CATEGORIES}
    for outcome in outcomes:
        totals[outcome.category] = totals.get(outcome.category, 0) + 1
    rendered = ", ".join(f"{totals[c]} {c}" for c in ACCOUNTING_CATEGORIES)
    return f"Story accounting: {len(outcomes)} discovered — {rendered}"


def print_story_accounting(outcomes: list[StoryOutcome]) -> None:
    """Print one accounting line per discovered story, then the totals line."""
    print(f"\n{'-' * 60}")
    print(f"Story accounting: {len(outcomes)} discovered story file(s)")
    print(f"{'-' * 60}")
    for outcome in outcomes:
        print(f"  {outcome.line}")
    print()
    print(accounting_summary_line(outcomes))


def rejected_update_failures(actions: list[SyncAction]) -> list[SyncAction]:
    """Recorded ``update_skipped`` actions whose cause was a 4xx rejection.

    The stories they name kept their tickets and their frontmatter, so nothing
    else in the run reports them; the CLI exits non-zero off this list so a
    rejected projection cannot ride a green run. The 404 skip reason is a stale
    or inaccessible key, not a rejection, and is deliberately not matched.
    """
    return [
        action
        for action in actions
        if action.action == "update_skipped"
        and REASON_HTTP_REJECTED_RE.fullmatch(str(action.details.get("reason", "")))
    ]


def uncreated_null_key_failures(outcomes: list[StoryOutcome]) -> list[StoryOutcome]:
    """Null-keyed stories a ``mode=all`` run neither created nor explicitly skipped.

    Under ``--all`` the whole corpus is in the target set, so a story that still
    has no ``jira_key`` when the run ends is a ticket the sync owed the board and
    did not file. That is the control-tower defect this story exists to make
    impossible, so the run fails with these named rather than exiting 0.
    """
    explicit = {
        SKIP_REASON_CANCELED,
        SKIP_REASON_CLOSED_EPIC,
        SKIP_REASON_RESURRECTION,
        SKIP_REASON_DEDUPE,
    }
    return [
        outcome
        for outcome in outcomes
        if outcome.jira_key is None
        and outcome.category != ACTION_CREATED
        and outcome.reason not in explicit
    ]


def _print_action(index: int, action: SyncAction) -> None:
    print(f"  [{index}] {action.action.upper()}: {action.slug}")
    if action.jira_key:
        print(f"      Jira key: {action.jira_key}")
    for k, v in action.details.items():
        if k == "fields":
            print(f"      Fields: {list(v.keys())}")
        else:
            print(f"      {k}: {v}")
    print()


def print_actions(actions: list[SyncAction]) -> None:
    """Print planned sync actions in a human-readable format.

    Waiting-set reconcile-sweep actions are rendered as a visually distinct
    trailer after the target-set actions, followed by a one-line summary so an
    operator can diagnose board state (promoted vs held, with reasons) from this
    log alone.
    """
    if not actions:
        print("No sync actions to perform.")
        return

    target_actions = [a for a in actions if a.action not in _RECONCILE_ACTIONS]
    reconcile_actions = [a for a in actions if a.action in _RECONCILE_ACTIONS]

    print(f"\n{'=' * 60}")
    print(f"Sync plan: {len(target_actions)} action(s)")
    print(f"{'=' * 60}\n")

    for i, action in enumerate(target_actions, 1):
        _print_action(i, action)

    if reconcile_actions:
        promoted = sum(1 for a in reconcile_actions if a.action == "reconcile_promoted")
        held = sum(1 for a in reconcile_actions if a.action == "reconcile_held")
        print(f"{'-' * 60}")
        print(f"Reconcile sweep: {len(reconcile_actions)} action(s)")
        print(f"{'-' * 60}\n")
        for i, action in enumerate(reconcile_actions, 1):
            _print_action(i, action)
        print(f"Reconcile sweep: {promoted} promoted, {held} held")
