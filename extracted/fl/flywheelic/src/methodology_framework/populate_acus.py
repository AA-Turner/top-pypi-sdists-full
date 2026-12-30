"""Scan story files for unpopulated agent_acus fields and backfill from Devin API.

The populator also owns the story-level **done-tier move** (METH-68): its
writeback is the moment a story file is edited last, so once the ACU backfill
leaves nothing more to write, a terminal, fully-populated, epic-less story is
retired into ``done/stories/`` in the same commit. Reading ticket status needs
Jira credentials; when they are absent the move sweep is skipped and the ACU
backfill behaves exactly as it did before.

It also owns the sidecar's **flow outcomes** (METH-105), derived from the
implementation PR at the same writeback. The ``Outcome derivation`` section below
carries the linkage and the definition each field is computed under; the report
half is :mod:`methodology_framework.metrics_report`.
"""

from __future__ import annotations

import glob
import json
import logging
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Callable, NamedTuple
from urllib.parse import quote_plus, urlsplit

import requests
import yaml

from methodology_framework import required_checks
from methodology_framework.done_moves import acus_unrecoverable, sweep_story_done_moves
from methodology_framework.jira_auth import resolve_jira_auth_config
from methodology_framework.jira_client import JiraClient
from methodology_framework.jira_discovery import (
    STATUS_NAME_DONE,
    STATUS_NAME_READY_FOR_AGENT,
    STATUS_NAME_WONT_DO,
)
from methodology_framework.metrics_report import write_metrics_pages
from methodology_framework.post_exec_gate import post_exec_fields
from methodology_framework.required_checks import JsonFetcher as JsonFetcher
from methodology_framework.story_model import (
    DEFAULT_STORIES_DIR,
    DONE_TIER,
    STORIES_TIER,
    JsonValue,
    SidecarDoc,
    build_sidecar_payload,
    jira_key_from_content,
    post_exec_yaml,
    read_flywheel_version,
    sidecar_path_for,
    split_at_post_exec_block,
    write_story_sidecar,
)

logger = logging.getLogger(__name__)

# Jira statuses that retire a story: the two terminal states of the shape's
# workflow. Compared by canonical NAME so the populator needs no shape
# discovery (see JiraClient.get_issue_status_name).
TERMINAL_STATUS_NAMES = frozenset({STATUS_NAME_DONE, STATUS_NAME_WONT_DO})

DEFAULT_DEVIN_API_ROOT = "https://api.devin.ai"

_SESSION_URL_RE = re.compile(
    r"agent_session_url:\s*[\"']?https://[^/\"'\s]+/sessions/([a-zA-Z0-9_-]+)[\"']?"
)
# The optional `(#.*)?` group absorbs trailing YAML inline comments (e.g.
# `agent_acus: pending  # filled by populator`). Without this, operator-added
# annotations on the pending line silently defeat the regex and the populator
# skips the file — same fail-silent class as the v2/v3 URL bug (task #74).
# The comment is dropped on replacement; once the value is numeric, the
# "pending" annotation is no longer truthful.
_ACUS_PENDING_RE = re.compile(
    r"^(\s*)agent_acus:\s*[\"']?pending[\"']?\s*(#.*)?$",
    re.MULTILINE,
)
_ACUS_NUMERIC_RE = re.compile(r"^\s*agent_acus:\s*[0-9]", re.MULTILINE)
_ACUS_PRESENT_RE = re.compile(r"^(\s*)agent_acus:\s*\S", re.MULTILINE)
_SESSION_URL_FIELD_RE = re.compile(r"^\s*agent_session_url:\s*", re.MULTILINE)
_SESSION_URL_VALUE_RE = re.compile(r"^\s*agent_session_url:\s*[\"']?([^\"'#\n]*)", re.MULTILINE)
_SESSION_URL_LINE_RE = re.compile(r"^(\s*)agent_session_url:\s*\S", re.MULTILINE)
_ACUS_LINE_RE = re.compile(r"^(\s*)agent_acus:\s*\S.*$", re.MULTILINE)
_IMPLEMENTATION_PR_URL_RE = re.compile(
    r"^https://github\.com/(?P<owner>[^/\s]+)/(?P<repo>[^/\s]+)/pull/"
    r"(?P<number>[0-9]+)(?:/(?:files)?)?/?$"
)

# agent_session_status: Devin's session lifecycle state at population time
# (e.g. "exit", "finished", "running"). Vendor-neutral name mirroring the
# agent_acus / agent_session_url pattern. The field is populator-only: agents
# don't emit "pending" at PR-open time because they can't predict their own
# session's terminal status. The populator captures whatever the v3 response's
# `status` field holds at populate time and writes it alongside agent_acus.
_STATUS_LINE_RE = re.compile(r"^(\s*)agent_session_status:\s*\S.*$", re.MULTILINE)


# ---------------------------------------------------------------------------
# Block anchoring
# ---------------------------------------------------------------------------
#
# Every field pattern above is applied to the post-execution notes block only,
# never to the whole file: a fossil `agent_acus: pending` above the maintained
# block (the METH-18 shape — a heading-less pseudo-block flattened out of an old
# template) would otherwise attract the ACU stamp, leaving the real field pending
# and the populated-precondition unmet. The block's bounds are
# ``story_model.split_at_post_exec_block``, shared with the merge gate and the
# done-move sweep; a file with no heading degrades to whole-file, which is the
# populator's pre-anchoring behavior.


def _block(content: str) -> str:
    """The slice of *content* the field reads apply to."""
    return split_at_post_exec_block(content)[1]


def _rewrite_in_block(content: str, rewrite: Callable[[str], tuple[str, str]]) -> tuple[str, str]:
    """Apply *rewrite* to the post-exec block of *content* and rejoin around it."""
    prefix, block, suffix = split_at_post_exec_block(content)
    new_block, action = rewrite(block)
    if not action:
        return content, ""
    return prefix + new_block + suffix, action


@dataclass
class SessionData:
    """Subset of Devin v3 session response that the populator persists.

    acus is required (the populator's primary purpose); status is informational
    audit metadata and may be absent from legacy / mid-lifecycle responses.
    """

    acus: float
    status: str | None
    # Session start (v3 ``created_at``); the ACU watcher's wall-clock check reads it.
    created_at: datetime | None = None


def parse_created_at(raw: object) -> datetime | None:
    """A v3 ``created_at`` — epoch seconds (or ms) or ISO-8601 — as aware UTC; else None."""
    if isinstance(raw, bool) or raw is None:
        return None
    if isinstance(raw, int | float):
        seconds = raw / 1000 if raw > 1e12 else raw
        return datetime.fromtimestamp(seconds, tz=UTC)
    if isinstance(raw, str):
        try:
            parsed = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)
    return None


class DevinAuthError(RuntimeError):
    """The Devin session API rejected the ACU credential (HTTP 401).

    A credential condition, not a per-session one: every lookup in the run would
    answer the same, so the scan aborts instead of skipping each story (METH-136).
    """

    def __init__(self, status_code: int, url: str) -> None:
        super().__init__(f"Devin session API rejected the ACU token (HTTP {status_code}) at {url}")
        self.status_code = status_code
        self.url = url

    @property
    def origin(self) -> str:
        parts = urlsplit(self.url)
        return f"{parts.scheme}://{parts.netloc}"


class SessionUnreadableError(RuntimeError):
    """One session is not readable by the ACU token (HTTP 403).

    ACU reads are authorized through a user's view of the session, so a 403 is a
    per-session condition — the session's creating principal is gone — not a
    rejected credential (DFCT-20261025). The scan records it and moves on.
    """

    def __init__(self, session_id: str, status_code: int, url: str) -> None:
        super().__init__(
            f"Devin session {session_id} is not readable by the ACU token "
            f"(HTTP {status_code}) at {url}"
        )
        self.session_id = session_id
        self.status_code = status_code
        self.url = url


class AuthoringSessionUnreadableError(RuntimeError):
    """A session named in a filing PR's description could not be read (METH-219).

    ``status_code`` is the HTTP status of the refused read, or None when the read
    failed without one. The story's authoring fields are written null and the run
    exits non-zero after its other work.
    """

    def __init__(
        self,
        session_id: str,
        status_code: int | None,
        filing_pr: str = "",
        *,
        detail: str = "",
        summary: str = "",
    ) -> None:
        status = f"HTTP {status_code}" if status_code is not None else "no HTTP status"
        super().__init__(f"Devin session {session_id} could not be read ({detail or status})")
        self.session_id = session_id
        self.status_code = status_code
        self.filing_pr = filing_pr
        self.outcome = f"could not be read ({detail or status})"
        self.summary = summary or (
            f"HTTP {status_code}" if status_code is not None else "no status"
        )


class AuthoringSessionZeroConsumptionError(AuthoringSessionUnreadableError):
    """A consumption read of a session a filing PR names answered ``total_acus`` 0 (METH-222).

    An authoring session that cost nothing is not believable; a figure not yet
    posted is. The story's authoring fields are written null, as for a refusal.
    """

    def __init__(self, session_id: str, source: str, filing_pr: str = "") -> None:
        super().__init__(session_id, 200, filing_pr, summary="zero consumption response")
        self.args = (f"Devin session {session_id}: the {source} returned total_acus 0",)
        self.outcome = f"has a zero consumption response (total_acus 0 from the {source})"


class AuthoringDivisionUnavailableError(RuntimeError):
    """A session with more than one filing cannot be divided by billing day (METH-224).

    Raised when the session's filings cannot be found and confirmed complete, or
    its ``consumption_by_date`` cannot be read or gives this filing nothing. The
    story's authoring fields are written null with a warning; unlike
    :class:`AuthoringSessionUnreadableError`, the run's exit result is unchanged.
    """

    def __init__(self, session_id: str, reason: str, filing_pr: str = "") -> None:
        super().__init__(f"Devin session {session_id}: {reason}")
        self.session_id = session_id
        self.reason = reason
        self.filing_pr = filing_pr


@dataclass
class PopulateResult:
    """Result of processing a single story file."""

    path: str
    session_id: str
    acus: float
    action: str  # "replaced" | "inserted"
    status: str | None = None  # Devin session status if captured (task #87)
    status_action: str = ""  # "replaced" | "inserted" | "" (no-op or absent)
    sidecar_path: str = ""  # completion sidecar written beside the story (METH-77)


def resolve_devin_session_api_root() -> str:
    """Return the API root used for Devin session/ACU lookups.

    The populator can use a session-specific root without changing the
    playbook registrar's DEVIN_API_ROOT behavior.
    """
    root = (
        os.environ.get("DEVIN_SESSION_API_ROOT", "").strip()
        or os.environ.get("DEVIN_API_ROOT", "").strip()
        or DEFAULT_DEVIN_API_ROOT
    )
    return root.rstrip("/") or DEFAULT_DEVIN_API_ROOT


def get_devin_api_root() -> str:
    """Backward-compatible alias for the populator's session API root."""
    return resolve_devin_session_api_root()


def extract_session_id(content: str) -> str | None:
    """Extract the Devin session ID from a story file's agent_session_url field."""
    m = _SESSION_URL_RE.search(_block(content))
    return m.group(1) if m else None


def _session_url(content: str) -> str | None:
    """Return the story's ``agent_session_url`` value, or None when unreadable.

    Read from the post-execution block only, like every other field read here: a
    fossil ``agent_session_url`` above the maintained block must not be the one
    the sidecar records as the executor.
    """
    m = _SESSION_URL_VALUE_RE.search(_block(content))
    if m is None:
        return None
    return m.group(1).strip() or None


def needs_population(content: str) -> bool:
    """Return True if the file has agent_acus pending or missing (with session URL present)."""
    content = _block(content)
    if _ACUS_PENDING_RE.search(content):
        return True
    has_session_url = _SESSION_URL_LINE_RE.search(content)
    has_acus = _ACUS_PRESENT_RE.search(content)
    return bool(has_session_url) and not bool(has_acus)


def rewrite_acus(content: str, acus_value: float) -> tuple[str, str]:
    """Rewrite agent_acus in the content. Returns (new_content, action).

    action is "replaced" if pending was replaced, "inserted" if the field was added.
    """
    return _rewrite_in_block(content, lambda block: _rewrite_acus_in_block(block, acus_value))


def _rewrite_acus_in_block(content: str, acus_value: float) -> tuple[str, str]:
    m = _ACUS_PENDING_RE.search(content)
    if m:
        indent = m.group(1)
        new_content = _ACUS_PENDING_RE.sub(f"{indent}agent_acus: {acus_value}", content)
        return new_content, "replaced"

    if _ACUS_NUMERIC_RE.search(content):
        return content, ""

    m = _SESSION_URL_LINE_RE.search(content)
    if m:
        indent = m.group(0).split("agent_session_url")[0]
        line_end = content.find("\n", m.start())
        if line_end == -1:
            insert_pos = len(content)
            new_content = content + f"\n{indent}agent_acus: {acus_value}"
        else:
            insert_pos = line_end + 1
            new_content = (
                content[:insert_pos] + f"{indent}agent_acus: {acus_value}\n" + content[insert_pos:]
            )
        return new_content, "inserted"

    return content, ""


def rewrite_status(content: str, status_value: str) -> tuple[str, str]:
    """Insert or replace agent_session_status in the post-exec block.

    Returns (new_content, action) where action is:
      - "replaced" if an existing agent_session_status line was overwritten
      - "inserted" if a new line was added after agent_acus / agent_session_url
      - "" if neither anchor was found (the caller has nowhere to anchor the
        insert — should not happen in practice because needs_population requires
        agent_session_url to exist)

    The field is inserted AFTER agent_acus when present (since acus is the
    primary populator field and status is supplementary metadata); falls back
    to inserting after agent_session_url for files that have a session URL but
    no acus line yet.
    """
    return _rewrite_in_block(content, lambda block: _rewrite_status_in_block(block, status_value))


def _rewrite_status_in_block(content: str, status_value: str) -> tuple[str, str]:
    # Replace path
    m = _STATUS_LINE_RE.search(content)
    if m:
        indent = m.group(1)
        new_content = _STATUS_LINE_RE.sub(
            f"{indent}agent_session_status: {status_value}",
            content,
            count=1,
        )
        return new_content, "replaced"

    # Insert path — anchor preferentially on agent_acus, fall back to session URL
    anchor = _ACUS_LINE_RE.search(content) or _SESSION_URL_LINE_RE.search(content)
    if anchor is None:
        return content, ""

    indent = anchor.group(1)
    line_end = content.find("\n", anchor.start())
    insert_line = f"{indent}agent_session_status: {status_value}"
    if line_end == -1:
        new_content = content + f"\n{insert_line}"
    else:
        insert_pos = line_end + 1
        new_content = content[:insert_pos] + f"{insert_line}\n" + content[insert_pos:]
    return new_content, "inserted"


def fetch_session_data_from_devin(
    session_id: str,
    api_token: str,
    org_id: str,
    api_root: str = DEFAULT_DEVIN_API_ROOT,
) -> SessionData | None:
    """Fetch ACU consumption and session status from Devin API for a session.

    Returns a SessionData (acus + optional status) or None on error / when no
    ACU field is present in the response.

    Devin API v3 (org-scoped, service-user auth):
      GET /v3/organizations/{org_id}/sessions/{devin_id}
    Returns JSON with ``acus_consumed`` (float) and ``status`` (string) at
    the top level among other fields. The populator persists both: ACU into
    ``agent_acus`` (the primary audit value) and status into
    ``agent_session_status`` (informational lifecycle metadata, task #87).

    The session ID extracted from story file URLs (public Devin or dedicated
    enterprise deployments) is the raw ID without prefix. The v3 path parameter
    expects the ``devin-`` prefix, so this function prepends it when
    constructing the URL.

    A 401 raises :class:`DevinAuthError` -- a rejected credential is the same
    answer for every session, so the caller aborts the run instead of skipping.
    A 403 raises :class:`SessionUnreadableError` -- one session the token cannot
    see, which the caller records and skips.

    Status is best-effort: if the response omits it (legacy sessions, partial
    payloads), the SessionData carries None and the rewriter skips inserting
    agent_session_status. acus is required — None response means populator
    skips the file entirely (preserves existing fail-loud behavior).
    """
    devin_id = f"devin-{session_id}" if not session_id.startswith("devin-") else session_id
    api_root = api_root.strip().rstrip("/") or DEFAULT_DEVIN_API_ROOT
    url = f"{api_root}/v3/organizations/{org_id}/sessions/{devin_id}"
    headers = {"Authorization": f"Bearer {api_token}"}
    try:
        resp = requests.get(url, headers=headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()
    except requests.HTTPError as exc:
        status_code = exc.response.status_code if exc.response is not None else None
        if status_code == 401:
            raise DevinAuthError(status_code, url) from exc
        if status_code == 403:
            raise SessionUnreadableError(session_id, status_code, url) from exc
        logger.warning("Devin API error for session %s: %s", session_id, exc)
        return None
    except (requests.ConnectionError, requests.Timeout) as exc:
        logger.warning("Devin API connection error for session %s: %s", session_id, exc)
        return None

    # v3 field name is "acus_consumed"; keep legacy fallbacks for robustness.
    acus: float | None = None
    for field in ("acus_consumed", "total_acus", "acus"):
        v = data.get(field)
        if v is not None:
            acus = float(v)
            break
    if acus is None:
        logger.warning(
            "Session %s: no ACU field found in response keys: %s",
            session_id,
            list(data.keys()),
        )
        return None

    status_raw = data.get("status")
    status = str(status_raw) if status_raw is not None else None
    return SessionData(
        acus=acus, status=status, created_at=parse_created_at(data.get("created_at"))
    )


SESSION_LIST_PAGE_SIZE = 200


def _normalized_pr_url(url: str) -> str:
    return url.strip().rstrip("/").lower()


def _bare_session_id(session_id: str) -> str:
    return session_id.removeprefix("devin-")


def fetch_pr_session_acus(
    pr_url: str,
    api_token: str,
    org_id: str,
    api_root: str = DEFAULT_DEVIN_API_ROOT,
) -> dict[str, float] | None:
    """Session id -> ``acus_consumed`` for every Devin session tied to *pr_url*.

    The published v3 spec documents no ``pr_url`` query parameter on
    ``GET /v3/organizations/{org_id}/sessions``, so every page is listed (cursor
    pagination: ``first``/``after``, ``has_next_page``/``end_cursor``) and the
    sessions whose ``pull_requests[].pr_url`` names *pr_url* are kept. A failed
    request returns None; no tied session returns ``{}``.
    """
    root = api_root.strip().rstrip("/") or DEFAULT_DEVIN_API_ROOT
    url = f"{root}/v3/organizations/{org_id}/sessions"
    headers = {"Authorization": f"Bearer {api_token}"}
    target = _normalized_pr_url(pr_url)
    found: dict[str, float] = {}
    cursor: str | None = None
    read = 0

    def failed(reason: object) -> None:
        logger.warning(
            "Devin session list walk for %s failed after reading %d session(s), kept %d: %s",
            pr_url,
            read,
            len(found),
            reason,
        )

    while True:
        params: dict[str, str | int] = {"first": SESSION_LIST_PAGE_SIZE}
        if cursor:
            params["after"] = cursor
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=30)
            resp.raise_for_status()
            page = resp.json()
        except (requests.RequestException, ValueError) as exc:
            failed(exc)
            return None
        if not isinstance(page, dict):
            failed("the list answered a non-object")
            return None
        items = _as_list(page.get("items"))
        read += len(items)
        for item in items:
            entry = _as_dict(item)
            tied = {
                _normalized_pr_url(_as_str(_as_dict(pr).get("pr_url")) or "")
                for pr in _as_list(entry.get("pull_requests"))
            }
            session_id = _as_str(entry.get("session_id"))
            acus = entry.get("acus_consumed")
            if target not in tied or not session_id:
                continue
            if isinstance(acus, (int, float)) and not isinstance(acus, bool):
                found[_bare_session_id(session_id)] = float(acus)
        cursor = _as_str(page.get("end_cursor"))
        if page.get("has_next_page") is not True or not cursor:
            logger.info(
                "Devin session list walk for %s: read %d session(s), kept %d",
                pr_url,
                read,
                len(found),
            )
            return found


SOURCE_SESSION_READ = "individual session read"
SOURCE_ORG_CONSUMPTION = "organization consumption read"
SOURCE_ENTERPRISE_CONSUMPTION = "enterprise consumption read"
SOURCE_SESSION_LIST = "session list"


class AuthoringRead(NamedTuple):
    """ACUs of one authoring session and the read they came from (``SOURCE_*``)."""

    acus: float
    source: str


CONSUMPTION_GRANTS = (
    "grant ViewOrgConsumption to an organization service user or "
    "ViewAccountConsumption to an enterprise service user"
)


class _ConsumptionFailure(NamedTuple):
    """Why one consumption read yielded no ``total_acus``, and its HTTP status if any."""

    reason: str
    status_code: int | None


def _read_consumption_total(url: str, headers: dict[str, str]) -> float | _ConsumptionFailure:
    """``total_acus`` from one consumption endpoint, or why the read failed."""
    try:
        resp = requests.get(url, headers=headers, timeout=30)
    except requests.RequestException as exc:
        return _ConsumptionFailure(f"no HTTP status ({exc})", None)
    if not resp.ok:
        return _ConsumptionFailure(f"HTTP {resp.status_code}", resp.status_code)
    try:
        total = _as_dict(resp.json()).get("total_acus")
    except ValueError:
        return _ConsumptionFailure(
            f"HTTP {resp.status_code} and a body that is not JSON", resp.status_code
        )
    if not isinstance(total, (int, float)) or isinstance(total, bool):
        return _ConsumptionFailure(
            f"HTTP {resp.status_code} and no numeric total_acus", resp.status_code
        )
    return float(total)


def _exhausted_consumption_error(
    session_id: str, organization: _ConsumptionFailure, enterprise: _ConsumptionFailure
) -> AuthoringSessionUnreadableError:
    """The unreadable-session error once both consumption reads have failed."""
    if organization.status_code == enterprise.status_code == 403:
        return AuthoringSessionUnreadableError(
            session_id,
            403,
            detail=(
                f"HTTP 403 from the {SOURCE_SESSION_READ}, the {SOURCE_ORG_CONSUMPTION} and the "
                f"{SOURCE_ENTERPRISE_CONSUMPTION}; {CONSUMPTION_GRANTS}"
            ),
        )

    def status(failure: _ConsumptionFailure) -> str:
        return f"HTTP {failure.status_code}" if failure.status_code is not None else "no status"

    return AuthoringSessionUnreadableError(
        session_id,
        enterprise.status_code if enterprise.status_code is not None else organization.status_code,
        detail=(
            f"HTTP 403 from the {SOURCE_SESSION_READ}; the {SOURCE_ORG_CONSUMPTION} failed with "
            f"{organization.reason}; the {SOURCE_ENTERPRISE_CONSUMPTION} failed with "
            f"{enterprise.reason}; {CONSUMPTION_GRANTS}"
        ),
        summary=f"organization {status(organization)}, enterprise {status(enterprise)}",
    )


def read_session_consumption_acus(
    session_id: str,
    api_token: str,
    org_id: str,
    api_root: str = DEFAULT_DEVIN_API_ROOT,
) -> AuthoringRead:
    """``total_acus`` of a session from Devin consumption, for a refused session read.

    ``GET /v3/organizations/{org_id}/consumption/daily/sessions/devin-<id>`` first,
    and ``GET /v3/enterprise/consumption/daily/sessions/devin-<id>`` once when that
    read fails — any unsuccessful HTTP status, a connection error or timeout, or no
    numeric ``total_acus`` (METH-223); neither is given a time range (METH-222).
    Both failing raises :class:`AuthoringSessionUnreadableError` naming each failure
    and both consumption grants; ``total_acus`` 0 from either raises
    :class:`AuthoringSessionZeroConsumptionError` without another read.
    """
    root = api_root.strip().rstrip("/") or DEFAULT_DEVIN_API_ROOT
    devin_id = f"devin-{_bare_session_id(session_id)}"
    headers = {"Authorization": f"Bearer {api_token}"}
    reads = (
        (SOURCE_ORG_CONSUMPTION, f"{root}/v3/organizations/{org_id}/consumption/daily/sessions"),
        (SOURCE_ENTERPRISE_CONSUMPTION, f"{root}/v3/enterprise/consumption/daily/sessions"),
    )
    failures: list[_ConsumptionFailure] = []
    for source, base in reads:
        total = _read_consumption_total(f"{base}/{devin_id}", headers)
        if isinstance(total, _ConsumptionFailure):
            failures.append(total)
            continue
        if total == 0:
            raise AuthoringSessionZeroConsumptionError(session_id, source)
        return AuthoringRead(total, source)
    raise _exhausted_consumption_error(session_id, *failures)


class DailyConsumption(NamedTuple):
    """A session's ``consumption_by_date`` as ``(date, acus)`` pairs, and the read it came from."""

    entries: list[tuple[int, float]]
    source: str


def _read_consumption_days(
    url: str, headers: dict[str, str]
) -> list[tuple[int, float]] | _ConsumptionFailure:
    """``consumption_by_date`` from one consumption endpoint, or why the read failed."""
    try:
        resp = requests.get(url, headers=headers, timeout=30)
    except requests.RequestException as exc:
        return _ConsumptionFailure(f"no HTTP status ({exc})", None)
    if not resp.ok:
        return _ConsumptionFailure(f"HTTP {resp.status_code}", resp.status_code)
    try:
        days = _as_dict(resp.json()).get("consumption_by_date")
    except ValueError:
        return _ConsumptionFailure(
            f"HTTP {resp.status_code} and a body that is not JSON", resp.status_code
        )
    if not isinstance(days, list):
        return _ConsumptionFailure(
            f"HTTP {resp.status_code} and no consumption_by_date", resp.status_code
        )
    entries: list[tuple[int, float]] = []
    for day in days:
        entry = _as_dict(day)
        date, acus = entry.get("date"), entry.get("acus")
        if (
            not isinstance(date, int)
            or isinstance(date, bool)
            or not isinstance(acus, (int, float))
            or isinstance(acus, bool)
        ):
            return _ConsumptionFailure(
                f"HTTP {resp.status_code} and a consumption_by_date entry without a numeric "
                "date and acus",
                resp.status_code,
            )
        entries.append((date, float(acus)))
    return entries


def read_session_consumption_days(
    session_id: str,
    api_token: str,
    org_id: str,
    api_root: str = DEFAULT_DEVIN_API_ROOT,
) -> DailyConsumption:
    """``consumption_by_date`` of a session with more than one filing (METH-224).

    The same two reads as :func:`read_session_consumption_acus`, in the same
    order and without a time range: organization first, enterprise once when that
    read fails or has no ``consumption_by_date``. Both failing raises
    :class:`AuthoringDivisionUnavailableError` naming each failure.
    """
    root = api_root.strip().rstrip("/") or DEFAULT_DEVIN_API_ROOT
    devin_id = f"devin-{_bare_session_id(session_id)}"
    headers = {"Authorization": f"Bearer {api_token}"}
    reads = (
        (SOURCE_ORG_CONSUMPTION, f"{root}/v3/organizations/{org_id}/consumption/daily/sessions"),
        (SOURCE_ENTERPRISE_CONSUMPTION, f"{root}/v3/enterprise/consumption/daily/sessions"),
    )
    failures: list[str] = []
    for source, base in reads:
        days = _read_consumption_days(f"{base}/{devin_id}", headers)
        if isinstance(days, _ConsumptionFailure):
            failures.append(f"the {source} failed with {days.reason}")
            continue
        return DailyConsumption(days, source)
    raise AuthoringDivisionUnavailableError(
        session_id, "no daily consumption: " + "; ".join(failures)
    )


def read_named_session_acus(
    session_id: str,
    api_token: str,
    org_id: str,
    api_root: str = DEFAULT_DEVIN_API_ROOT,
) -> AuthoringRead:
    """ACUs of a session a filing PR names, read like the implementation session.

    A refused (HTTP 403) read falls back to :func:`read_session_consumption_acus`;
    a successful one never reads consumption. Raises
    :class:`AuthoringSessionUnreadableError` when no read yields a cost, so the
    story's authoring fields are null rather than undercounted.
    """
    try:
        data = fetch_session_data_from_devin(session_id, api_token, org_id, api_root)
    except SessionUnreadableError:
        return read_session_consumption_acus(session_id, api_token, org_id, api_root)
    except DevinAuthError as exc:
        raise AuthoringSessionUnreadableError(session_id, exc.status_code) from exc
    if data is None:
        raise AuthoringSessionUnreadableError(session_id, None)
    return AuthoringRead(data.acus, SOURCE_SESSION_READ)


_PR_BODY_SESSION_LINK_RE = re.compile(
    r"https://[^/\s\"'<>]+/(?:desktop/session|sessions)/(?:devin-)?([a-zA-Z0-9_]+)"
)


def session_ids_in_pr_body(body: str | None) -> list[str]:
    """Distinct Devin session ids linked in a PR description, in order of first link.

    Both forms the Devin bot banner writes count — ``https://<host>/sessions/<id>``
    and ``https://<host>/desktop/session/<id>`` — on any host, like
    :func:`extract_session_id`.
    """
    return list(dict.fromkeys(_PR_BODY_SESSION_LINK_RE.findall(body or "")))


def fetch_acus_from_devin(
    session_id: str,
    api_token: str,
    org_id: str,
    api_root: str = DEFAULT_DEVIN_API_ROOT,
) -> float | None:
    """Backward-compatible shim returning only the ACU value.

    Preserved so existing callers and contract-level integration tests keep
    working unchanged. New code SHOULD call ``fetch_session_data_from_devin``
    directly to also capture the session status (task #87).
    """
    data = fetch_session_data_from_devin(session_id, api_token, org_id, api_root)
    return data.acus if data is not None else None


# ---------------------------------------------------------------------------
# Outcome derivation
# ---------------------------------------------------------------------------
#
# The sidecar's ``outcomes`` block records how a story FLOWED, next to the stamps
# that record what it cost. Every value comes from the implementation PR, and
# every value is nullable: a field that cannot be derived is ``null`` with the
# reason logged, never a guess (METH-101's null discipline).
#
# Linkage. The implementation PR is the one whose merge introduced the story's
# populated post-execution notes: the first commit in the story file's history
# whose blob carries agent-written notes (nonzero ``actual_hours`` plus an agent
# session URL or an explicit ``not_applicable``). This repo squash-merges, so that
# commit IS the PR's commit on the default branch and
# ``GET /repos/{slug}/commits/{sha}/pulls`` resolves it. A story whose
# implementation landed in ANOTHER repo has no such commit here (only its own
# filing and writeback commits), so it derives ``None`` -- the whole block is null
# with the reason logged, and no cross-repo API traversal is attempted (v1 scope).
#
# Field definitions, stated because they are only interpretable if stated:
#
# * ``first_pass_ci`` -- every REQUIRED status check on the head of the PR's
#   FIRST PUSH concluded ``success``; advisory check runs are never read.
#   "Required" is the union of the ``required_status_checks`` contexts of the
#   repository's active branch rulesets covering the default branch
#   (:func:`required_check_names`), else the job names of
#   ``.github/workflows/ci.yml``; a check run counts when it matches a required
#   context (:func:`check_run_matches`). "First pushed head" is the newest PR
#   commit dated at or before the PR's ``created_at``, i.e. the head the branch
#   carried when the PR opened -- NOT the merge ref and not the final head. First
#   rule that applies wins: a required name with no matching run -> null; a
#   matching run in ``FAILING_CONCLUSIONS`` -> false; a matching run not yet
#   concluded -> null; matching runs ``skipped``/``neutral`` are no evidence and
#   dropped, none left -> null; every remaining run ``success`` -> true. Also null
#   when the PR has no commit at or before its creation or no required set is
#   known.
# * ``fix_commits_after_first_red`` -- PR commits dated after the earliest
#   required-check run (the same matching filter as ``first_pass_ci``) concluded
#   in ``FAILING_CONCLUSIONS`` on any of the PR's commits. Null when the PR's
#   commits carry no matching check runs or no required set is known; ``0`` when
#   no required check ever went red.
# * ``review_cycles`` -- rounds of review -> author-commit alternation: walking the
#   merged timeline of review submissions, review comments (both excluding the PR
#   author's own) and PR commits, a cycle opens at the first review event after
#   the last commit and closes at the next commit. Only closed cycles count, so
#   review activity after the final push is not a cycle.
# * ``open_to_merge_hours`` -- ``merged_at - created_at`` in hours, two decimals.
#   Null on an unmerged PR.
# * ``additions`` / ``deletions`` / ``changed_files`` -- the PR's MERGE-STATE
#   TOTALS: the counts the PR document carries once the branch has reached its
#   final head, i.e. the diff that was merged, not the diff of the first push and
#   not the sum of the per-commit stats (a line touched twice counts once in the
#   totals and twice in the sum). Null when the PR document does not carry them.
# * ``review_churn_loc`` -- additions+deletions summed over the PR's
#   POST-FIRST-HEAD COMMITS: the commits later than the first pushed head defined
#   above, i.e. everything pushed once the PR was open for review. Unlike the
#   merge-state totals this IS a per-commit sum, because rewriting the same line
#   in three review rounds is three rounds of churn. ``0`` for a PR with no
#   post-open commits; null when the first pushed head is unknown or a commit's
#   stats cannot be read.
#
# LOC is a covariate, never a target: these fields exist so the report can
# normalize the fields above by size, and no threshold, goal or verdict is
# attached to them anywhere. The named outlier class is the
# recorded-fixture/generated-file PR -- the METH-102 shape, thousands of fixture
# lines behind a small change -- which legitimately dominates the LOC columns and
# is CONTEXT for reading the other outcomes, not an anomaly to exclude.

# Check-run conclusions that count as red for ``fix_commits_after_first_red``.
# ``cancelled`` is included: a cancelled run is a run that did not report green,
# and on this corpus cancellations are superseded pushes, which is precisely the
# fix-commit signal.
FAILING_CONCLUSIONS = frozenset({"failure", "timed_out", "action_required", "cancelled", "stale"})

# Conclusions that are evidence neither way: a gated job skipped, an app's
# informational verdict.
NO_EVIDENCE_CONCLUSIONS = frozenset({"skipped", "neutral"})

CI_WORKFLOW_PATH = Path(".github") / "workflows" / "ci.yml"

# The document written into the sidecar. Order is the AC's order; every value is
# nullable.
OUTCOME_FIELDS = (
    "pr_number",
    "opened_at",
    "merged_at",
    "open_to_merge_hours",
    "first_pass_ci",
    "fix_commits_after_first_red",
    "review_cycles",
    "additions",
    "deletions",
    "changed_files",
    "review_churn_loc",
    "review_cost_usd",
    "review_runs",
    "ready_to_merge_hours",
    "refutation_cost_usd",
    "refutation_runs",
    "drift_events_by_type",
    "authoring_stages",
    "second_review_findings",
)
# New fields append, so existing positions never move under schema_version 1.
# ``ready_to_merge_hours`` reads Jira's changelog rather than the PR; ``source``
# is story-level join provenance added by ``derive_story_outcomes``.

# ``GET`` paths of the GitHub REST API this module reads are injected as a
# ``JsonFetcher`` (path -> parsed JSON or None, from ``required_checks``) so the
# derivation is testable against recorded responses rather than a live API.

DEFAULT_GITHUB_API_ROOT = "https://api.github.com"


@dataclass
class StoryOutcomes:
    """One story's PR-derived flow outcomes. Every field is nullable."""

    pr_number: int | None = None
    opened_at: str | None = None
    merged_at: str | None = None
    open_to_merge_hours: float | None = None
    first_pass_ci: bool | None = None
    fix_commits_after_first_red: int | None = None
    review_cycles: int | None = None
    additions: int | None = None
    deletions: int | None = None
    changed_files: int | None = None
    review_churn_loc: int | None = None
    review_cost_usd: float | None = None
    review_runs: int | None = None
    ready_to_merge_hours: float | None = None
    refutation_cost_usd: float | None = None
    refutation_runs: int | None = None
    drift_events_by_type: dict[str, int] | None = None
    authoring_stages: SidecarDoc | None = None
    second_review_findings: int | None = None

    def as_payload(self) -> SidecarDoc:
        """The sidecar block: the fields in AC order, nulls included."""
        return {
            "pr_number": self.pr_number,
            "opened_at": self.opened_at,
            "merged_at": self.merged_at,
            "open_to_merge_hours": self.open_to_merge_hours,
            "first_pass_ci": self.first_pass_ci,
            "fix_commits_after_first_red": self.fix_commits_after_first_red,
            "review_cycles": self.review_cycles,
            "additions": self.additions,
            "deletions": self.deletions,
            "changed_files": self.changed_files,
            "review_churn_loc": self.review_churn_loc,
            "review_cost_usd": self.review_cost_usd,
            "review_runs": self.review_runs,
            "ready_to_merge_hours": self.ready_to_merge_hours,
            "refutation_cost_usd": self.refutation_cost_usd,
            "refutation_runs": self.refutation_runs,
            "drift_events_by_type": (
                None if self.drift_events_by_type is None else dict(self.drift_events_by_type)
            ),
            "authoring_stages": self.authoring_stages,
            "second_review_findings": self.second_review_findings,
        }


def build_github_fetcher(
    token: str,
    *,
    api_root: str = DEFAULT_GITHUB_API_ROOT,
) -> JsonFetcher:
    """Return a fetcher reading paths off the GitHub REST API.

    Every failure — HTTP error, connection error, unparseable body — resolves to
    ``None`` and is logged, because an unreadable response must degrade the
    field it feeds to null rather than fail the ACU writeback.
    """
    root = api_root.strip().rstrip("/") or DEFAULT_GITHUB_API_ROOT
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    def fetch(path: str) -> JsonValue | None:
        url = f"{root}/{path.lstrip('/')}"
        try:
            resp = requests.get(url, headers=headers, params={"per_page": 100}, timeout=30)
            resp.raise_for_status()
            parsed: JsonValue = resp.json()
        except (requests.RequestException, json.JSONDecodeError) as exc:
            logger.warning("GitHub API read failed for %s: %s", path, exc)
            return None
        return parsed

    return fetch


def _as_list(value: JsonValue | None) -> list[JsonValue]:
    return value if isinstance(value, list) else []


def _as_dict(value: JsonValue | None) -> dict[str, JsonValue]:
    return value if isinstance(value, dict) else {}


def _as_str(value: JsonValue | None) -> str | None:
    return value if isinstance(value, str) and value else None


def _as_int(value: JsonValue | None) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _parse_ts(value: JsonValue | None) -> datetime | None:
    text = _as_str(value)
    if text is None:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        logger.info("outcomes: unparseable timestamp %r", text)
        return None


def notes_written(content: str) -> bool:
    """True when *content*'s post-execution notes carry agent-written values.

    Deliberately NOT :func:`done_moves.post_exec_populated`: that predicate wants
    ``agent_acus`` settled, which only the populator's own writeback commit
    satisfies. The implementation PR is the commit where the AGENT wrote its
    notes, with ``agent_acus`` still ``pending``.
    """
    notes = post_exec_yaml(content)
    hours = notes.get("actual_hours")
    session_url = notes.get("agent_session_url")
    session_url_text = session_url if isinstance(session_url, str) else ""
    if "not_applicable" in session_url_text.lower():
        return True
    if not session_url_text.strip():
        return False
    return isinstance(hours, (int, float)) and not isinstance(hours, bool) and float(hours) != 0.0


def _story_history_paths(story_path: Path, stories_root: Path) -> list[str]:
    """Repo-relative pathspecs a story's history can live under.

    The retire move renames ``<root>/stories/<slug>.md`` to
    ``<root>/done/stories/<slug>.md``, and git's rename following is unreliable
    across a commit that also rewrites the file, so both tier paths are passed as
    pathspecs instead.
    """
    return [
        (stories_root / STORIES_TIER / story_path.name).as_posix(),
        (stories_root / DONE_TIER / STORIES_TIER / story_path.name).as_posix(),
        story_path.as_posix(),
    ]


def _git(args: list[str], repo_root: Path) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        logger.warning("outcomes: git %s failed: %s", " ".join(args), exc)
        return None
    if proc.returncode != 0:
        logger.info("outcomes: git %s exited %d: %s", " ".join(args), proc.returncode, proc.stderr)
        return None
    return proc.stdout


def find_notes_commit(
    story_path: Path,
    stories_root: Path,
    *,
    repo_root: Path,
) -> str | None:
    """SHA of the commit that introduced *story_path*'s agent-written notes.

    Walks the story file's commits oldest-first and returns the first whose blob
    satisfies :func:`notes_written`. None (logged) when the file has no history in
    this repo or when no revision of it carries written notes — the cross-repo and
    not-yet-executed cases.
    """
    pathspecs = _story_history_paths(story_path, stories_root)
    log = _git(["log", "--reverse", "--format=%H", "--", *pathspecs], repo_root)
    if not log:
        logger.info("outcomes: no history for %s in this repo", story_path)
        return None
    for sha in log.split():
        for pathspec in pathspecs:
            blob = _git(["show", f"{sha}:{pathspec}"], repo_root)
            if blob is None:
                continue
            if notes_written(blob):
                return sha
            break
    logger.info(
        "outcomes: no revision of %s carries agent-written post-execution notes "
        "(cross-repo implementation, or notes never written here)",
        story_path,
    )
    return None


def derive_pr_number(commit_sha: str, repo_slug: str, fetch: JsonFetcher) -> int | None:
    """The PR of *commit_sha* in *repo_slug*, or None (logged) when there is none."""
    pulls = _as_list(fetch(f"repos/{repo_slug}/commits/{commit_sha}/pulls"))
    candidates: list[int] = []
    for pull in pulls:
        entry = _as_dict(pull)
        base_repo = _as_dict(_as_dict(entry.get("base")).get("repo"))
        number = entry.get("number")
        if _as_str(base_repo.get("full_name")) != repo_slug:
            continue
        if isinstance(number, int) and not isinstance(number, bool):
            candidates.append(number)
    if not candidates:
        logger.info(
            "outcomes: no %s pull request contains commit %s — outcomes are null",
            repo_slug,
            commit_sha,
        )
        return None
    return min(candidates)


def _pr_commits(pr_number: int, repo_slug: str, fetch: JsonFetcher) -> list[tuple[str, datetime]]:
    """The PR's commits as ``(sha, pushed-at)`` pairs, oldest-first.

    The committer date is the timestamp: it is the moment the commit reached its
    final form on the branch, and it is what the API exposes about ordering.
    """
    commits: list[tuple[str, datetime]] = []
    for raw in _as_list(fetch(f"repos/{repo_slug}/pulls/{pr_number}/commits")):
        entry = _as_dict(raw)
        sha = _as_str(entry.get("sha"))
        when = _parse_ts(_as_dict(_as_dict(entry.get("commit")).get("committer")).get("date"))
        if sha is None or when is None:
            continue
        commits.append((sha, when))
    commits.sort(key=lambda pair: pair[1])
    return commits


def _check_runs(sha: str, repo_slug: str, fetch: JsonFetcher) -> list[dict[str, JsonValue]]:
    payload = _as_dict(fetch(f"repos/{repo_slug}/commits/{sha}/check-runs"))
    return [_as_dict(run) for run in _as_list(payload.get("check_runs"))]


def _first_pushed_index(
    pr_number: int,
    commits: list[tuple[str, datetime]],
    opened: datetime | None,
) -> int | None:
    """Index in *commits* of the PR's first pushed head, or None (logged).

    The newest commit dated at or before the PR opened. Both ``first_pass_ci``
    (the head itself) and ``review_churn_loc`` (everything after it) are defined
    against it, so it is resolved once off the already-fetched commit list.
    """
    if opened is None:
        logger.info(
            "outcomes: PR #%d has no created_at — its first pushed head is unknown",
            pr_number,
        )
        return None
    indexes = [index for index, (_, when) in enumerate(commits) if when <= opened]
    if not indexes:
        logger.info(
            "outcomes: PR #%d has no commit dated at or before it opened — "
            "the first pushed head is unknown",
            pr_number,
        )
        return None
    return indexes[-1]


# The rulesets reader lives in ``required_checks`` (shared with ``writeback_merge``);
# re-exported here so ``populate_acus.required_check_names`` keeps its callers.
required_check_names = required_checks.required_check_names


def ci_job_names(repo_root: Path) -> frozenset[str] | None:
    """The job names of *repo_root*'s ``.github/workflows/ci.yml`` (``name`` else the id)."""
    try:
        parsed = yaml.safe_load((repo_root / CI_WORKFLOW_PATH).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    jobs = parsed.get("jobs") if isinstance(parsed, dict) else None
    if not isinstance(jobs, dict):
        return None
    names = set()
    for job_id, job in jobs.items():
        name = job.get("name") if isinstance(job, dict) else None
        names.add(name if isinstance(name, str) and name else str(job_id))
    return frozenset(names) or None


@dataclass(frozen=True)
class RequiredChecks:
    """A resolved required set; ``names`` None means none could be determined."""

    names: frozenset[str] | None


def resolve_required_checks(
    repo_slug: str,
    fetch: JsonFetcher,
    *,
    repo_root: Path | None,
) -> RequiredChecks:
    """The rulesets' required set, else the checkout's ``ci.yml`` job names, else None."""
    names = required_check_names(repo_slug, fetch)
    if names is not None:
        return RequiredChecks(names)
    fallback = ci_job_names(repo_root) if repo_root is not None else None
    if fallback is None:
        logger.info(
            "first_pass_ci: rulesets unreadable and no ci.yml job names — "
            "first_pass_ci and fix_commits_after_first_red are null"
        )
        return RequiredChecks(None)
    logger.info(
        "first_pass_ci: rulesets unreadable — using ci.yml job names (%s)",
        ", ".join(sorted(fallback)),
    )
    return RequiredChecks(fallback)


def check_run_matches(run_name: str, context: str) -> bool:
    """Whether a check run named *run_name* reports the required *context*.

    It does when the name equals the context (the form this repository's
    ``main-protection`` ruleset uses), when the context is GitHub's display form
    ``<workflow name> / <run name>`` or otherwise ends in `` / <run name>``, or --
    for a ``ci.yml`` job id that calls a reusable workflow, whose runs are named
    ``<job id> / <called job>`` -- when the run name's first segment is the context.
    """
    return (
        run_name == context
        or context.rsplit(" / ", 1)[-1] == run_name
        or run_name.split(" / ", 1)[0] == context
    )


def _matching_runs(
    runs: list[dict[str, JsonValue]], required: frozenset[str]
) -> list[dict[str, JsonValue]]:
    return [
        run
        for run in runs
        if any(check_run_matches(_as_str(run.get("name")) or "", ctx) for ctx in required)
    ]


def _derive_first_pass_ci(
    pr_number: int,
    repo_slug: str,
    fetch: JsonFetcher,
    commits: list[tuple[str, datetime]],
    head_index: int | None,
    required: frozenset[str] | None,
) -> bool | None:
    if head_index is None:
        logger.info(
            "outcomes: PR #%d's first pushed head is unknown — first_pass_ci is null",
            pr_number,
        )
        return None
    if required is None:
        logger.info(
            "outcomes: PR #%d has no known required checks — first_pass_ci is null", pr_number
        )
        return None
    head = commits[head_index][0]
    runs = _check_runs(head, repo_slug, fetch)
    if not runs:
        logger.info(
            "outcomes: no check runs recorded on PR #%d's first pushed head %s — "
            "first_pass_ci is null",
            pr_number,
            head,
        )
        return None
    names = [_as_str(run.get("name")) or "" for run in runs]
    uncovered = sorted(
        ctx for ctx in required if not any(check_run_matches(n, ctx) for n in names)
    )
    if uncovered:
        logger.info(
            "outcomes: required check(s) %s have no run on PR #%d's first pushed head %s — "
            "first_pass_ci is null",
            ", ".join(uncovered),
            pr_number,
            head,
        )
        return None
    conclusions = [_as_str(run.get("conclusion")) for run in _matching_runs(runs, required)]
    if any(conclusion in FAILING_CONCLUSIONS for conclusion in conclusions):
        return False
    if any(conclusion is None for conclusion in conclusions):
        logger.info(
            "outcomes: a required check run on PR #%d's first pushed head %s has not "
            "concluded — first_pass_ci is null",
            pr_number,
            head,
        )
        return None
    evidence = [c for c in conclusions if c not in NO_EVIDENCE_CONCLUSIONS]
    if not evidence:
        logger.info(
            "outcomes: every required check run on PR #%d's first pushed head %s was "
            "skipped or neutral — first_pass_ci is null",
            pr_number,
            head,
        )
        return None
    if all(conclusion == "success" for conclusion in evidence):
        return True
    logger.info(
        "outcomes: a required check run on PR #%d's first pushed head %s concluded %s — "
        "first_pass_ci is null",
        pr_number,
        head,
        ", ".join(sorted({c for c in evidence if c and c != "success"})),
    )
    return None


def _commit_loc(sha: str, repo_slug: str, fetch: JsonFetcher) -> int | None:
    """One commit's additions+deletions, or None when its stats are unreadable."""
    stats = _as_dict(_as_dict(fetch(f"repos/{repo_slug}/commits/{sha}")).get("stats"))
    additions = _as_int(stats.get("additions"))
    deletions = _as_int(stats.get("deletions"))
    if additions is None or deletions is None:
        return None
    return additions + deletions


@dataclass
class CommitWalk:
    """The fields derived from one traversal of the PR's commits."""

    fix_commits_after_first_red: int | None = None
    review_churn_loc: int | None = None


def _walk_commits(
    pr_number: int,
    repo_slug: str,
    fetch: JsonFetcher,
    commits: list[tuple[str, datetime]],
    head_index: int | None,
    required: frozenset[str] | None,
) -> CommitWalk:
    """Walk the PR's commits once, deriving the fix count and the review churn.

    Both fields are sums over the same commit list under different cutoffs, so
    they share this single traversal: two walks of one list drift the moment one
    of them changes.
    """
    first_red: datetime | None = None
    saw_runs = False
    churn: int | None = 0 if head_index is not None else None
    for index, (sha, _) in enumerate(commits):
        runs = _check_runs(sha, repo_slug, fetch) if required is not None else []
        for run in _matching_runs(runs, required or frozenset()):
            saw_runs = True
            if _as_str(run.get("conclusion")) not in FAILING_CONCLUSIONS:
                continue
            when = _parse_ts(run.get("completed_at")) or _parse_ts(run.get("started_at"))
            if when is not None and (first_red is None or when < first_red):
                first_red = when
        if churn is None or head_index is None or index <= head_index:
            continue
        loc = _commit_loc(sha, repo_slug, fetch)
        if loc is None:
            logger.info(
                "outcomes: PR #%d's commit %s carries no readable stats — "
                "review_churn_loc is null",
                pr_number,
                sha,
            )
            churn = None
            continue
        churn += loc

    if head_index is None:
        logger.info(
            "outcomes: PR #%d's first pushed head is unknown — review_churn_loc is null",
            pr_number,
        )

    fix_commits: int | None
    if not saw_runs:
        logger.info(
            "outcomes: PR #%d's commits carry no required check runs — "
            "fix_commits_after_first_red is null",
            pr_number,
        )
        fix_commits = None
    elif first_red is None:
        fix_commits = 0
    else:
        fix_commits = sum(1 for _, when in commits if when > first_red)
    return CommitWalk(fix_commits_after_first_red=fix_commits, review_churn_loc=churn)


def _review_events(
    pr_number: int,
    repo_slug: str,
    fetch: JsonFetcher,
    author: str | None,
) -> list[datetime] | None:
    """Timestamps of reviews and review comments by anyone but the PR author."""
    reviews = fetch(f"repos/{repo_slug}/pulls/{pr_number}/reviews")
    comments = fetch(f"repos/{repo_slug}/pulls/{pr_number}/comments")
    if reviews is None or comments is None:
        return None
    events: list[datetime] = []
    for raw, field in ((reviews, "submitted_at"), (comments, "created_at")):
        for item in _as_list(raw):
            entry = _as_dict(item)
            login = _as_str(_as_dict(entry.get("user")).get("login"))
            if login is not None and login == author:
                continue
            when = _parse_ts(entry.get(field))
            if when is not None:
                events.append(when)
    events.sort()
    return events


def _derive_review_cycles(
    pr_number: int,
    repo_slug: str,
    fetch: JsonFetcher,
    commits: list[tuple[str, datetime]],
    author: str | None,
) -> int | None:
    events = _review_events(pr_number, repo_slug, fetch, author)
    if events is None:
        logger.info("outcomes: PR #%d's reviews are unreadable — review_cycles is null", pr_number)
        return None
    cycles = 0
    cycle_open = False
    timeline: list[tuple[datetime, bool]] = [(when, True) for when in events]
    timeline += [(when, False) for _, when in commits]
    # Reviews sort before a commit at the same instant: the commit closes the
    # cycle that review opened rather than preceding it.
    timeline.sort(key=lambda item: (item[0], not item[1]))
    for _, is_review in timeline:
        if is_review:
            cycle_open = True
        elif cycle_open:
            cycles += 1
            cycle_open = False
    return cycles


def derive_outcomes_for_pr(
    pr_number: int,
    repo_slug: str,
    fetch: JsonFetcher,
    *,
    pull: dict[str, JsonValue] | None = None,
    required: RequiredChecks | None = None,
    repo_root: Path | None = None,
) -> StoryOutcomes:
    """Derive one PR's outcomes, optionally reusing its pull document.

    *required* is the already-resolved required set; absent it the set is
    resolved here (:func:`resolve_required_checks`, the ``ci.yml`` fallback read
    under *repo_root* when given).
    """
    pull_data = _as_dict(fetch(f"repos/{repo_slug}/pulls/{pr_number}")) if pull is None else pull
    if not pull_data:
        logger.info(
            "outcomes: PR #%d is unreadable — only its number is recorded",
            pr_number,
        )
        return StoryOutcomes(pr_number=pr_number)

    opened_at = _as_str(pull_data.get("created_at"))
    merged_at = _as_str(pull_data.get("merged_at"))
    opened = _parse_ts(opened_at)
    merged = _parse_ts(merged_at)
    hours: float | None = None
    if opened is not None and merged is not None:
        hours = round((merged - opened).total_seconds() / 3600.0, 2)
    elif merged_at is None:
        logger.info("outcomes: PR #%d is not merged — open_to_merge_hours is null", pr_number)

    additions = _as_int(pull_data.get("additions"))
    deletions = _as_int(pull_data.get("deletions"))
    changed_files = _as_int(pull_data.get("changed_files"))
    if additions is None or deletions is None or changed_files is None:
        logger.info(
            "outcomes: PR #%d's document carries no size totals — "
            "additions, deletions and changed_files are null",
            pr_number,
        )

    author = _as_str(_as_dict(pull_data.get("user")).get("login"))
    commits = _pr_commits(pr_number, repo_slug, fetch)
    if not commits:
        logger.info(
            "outcomes: PR #%d's commits are unreadable — its check and cycle fields are null",
            pr_number,
        )
        return StoryOutcomes(
            pr_number=pr_number,
            opened_at=opened_at,
            merged_at=merged_at,
            open_to_merge_hours=hours,
            additions=additions,
            deletions=deletions,
            changed_files=changed_files,
        )

    if required is None:
        required = resolve_required_checks(repo_slug, fetch, repo_root=repo_root)
    head_index = _first_pushed_index(pr_number, commits, opened)
    walk = _walk_commits(pr_number, repo_slug, fetch, commits, head_index, required.names)
    return StoryOutcomes(
        pr_number=pr_number,
        opened_at=opened_at,
        merged_at=merged_at,
        open_to_merge_hours=hours,
        first_pass_ci=_derive_first_pass_ci(
            pr_number, repo_slug, fetch, commits, head_index, required.names
        ),
        fix_commits_after_first_red=walk.fix_commits_after_first_red,
        review_cycles=_derive_review_cycles(pr_number, repo_slug, fetch, commits, author),
        additions=additions,
        deletions=deletions,
        changed_files=changed_files,
        review_churn_loc=walk.review_churn_loc,
    )


# The review workflow's sticky comment opens with this marker; once a run has
# recorded a cost it reads ``<!-- flywheel-review cost_usd=<4 dp> runs=<n> -->``.
REVIEW_MARKER_PREFIX = "<!-- flywheel-review"
REVIEW_COMMENT_AUTHOR = "github-actions[bot]"
_REVIEW_MARKER_RE = re.compile(r"<!-- flywheel-review(?P<attrs>[^>]*)-->")
_REVIEW_COST_RE = re.compile(r"\bcost_usd=(\d+(?:\.\d+)?)")
_REVIEW_RUNS_RE = re.compile(r"\bruns=(\d+)")


@dataclass(frozen=True)
class ReviewCost:
    """The cumulative Claude Review cost one PR's sticky comment records."""

    cost_usd: float
    runs: int


def parse_review_marker(body: str) -> ReviewCost | None:
    """The cost a sticky review comment's marker records, or None without both keys."""
    if not body.startswith(REVIEW_MARKER_PREFIX):
        return None
    match = _REVIEW_MARKER_RE.match(body)
    if match is None:
        return None
    cost = _REVIEW_COST_RE.search(match.group("attrs"))
    runs = _REVIEW_RUNS_RE.search(match.group("attrs"))
    if cost is None or runs is None:
        return None
    return ReviewCost(cost_usd=float(cost.group(1)), runs=int(runs.group(1)))


# The refutation job writes its block inside the same sticky comment, after the
# review line; its opening marker reads
# ``<!-- flywheel-refutation cost_usd=<4 dp> runs=<n> round=<n> -->``.
REFUTATION_MARKER_PREFIX = "<!-- flywheel-refutation"
_REFUTATION_MARKER_RE = re.compile(r"<!-- flywheel-refutation(?P<attrs>[^>]*)-->")


def parse_refutation_marker(body: str) -> ReviewCost | None:
    """The cost a sticky comment's refutation marker records, or None without both keys.

    The block sits after the review line, so the marker is searched for anywhere in
    *body*; ``round=`` is ignored here.
    """
    match = _REFUTATION_MARKER_RE.search(body)
    if match is None:
        return None
    cost = _REVIEW_COST_RE.search(match.group("attrs"))
    runs = _REVIEW_RUNS_RE.search(match.group("attrs"))
    if cost is None or runs is None:
        return None
    return ReviewCost(cost_usd=float(cost.group(1)), runs=int(runs.group(1)))


def _sticky_marker_cost(
    pr_number: int,
    repo_slug: str,
    fetch: JsonFetcher,
    parse: Callable[[str], ReviewCost | None],
) -> ReviewCost | None:
    for comment in _as_list(fetch(f"repos/{repo_slug}/issues/{pr_number}/comments")):
        entry = _as_dict(comment)
        if _as_str(_as_dict(entry.get("user")).get("login")) != REVIEW_COMMENT_AUTHOR:
            continue
        cost = parse(_as_str(entry.get("body")) or "")
        if cost is not None:
            return cost
    return None


def review_cost_for_pr(pr_number: int, repo_slug: str, fetch: JsonFetcher) -> ReviewCost | None:
    """The review cost recorded on *pr_number*'s sticky comment, or None."""
    return _sticky_marker_cost(pr_number, repo_slug, fetch, parse_review_marker)


def refutation_cost_for_pr(
    pr_number: int, repo_slug: str, fetch: JsonFetcher
) -> ReviewCost | None:
    """The refutation cost recorded on *pr_number*'s sticky comment, or None."""
    return _sticky_marker_cost(pr_number, repo_slug, fetch, parse_refutation_marker)


_AUTHORING_STAGES = ("requirements", "outlines", "stories")
_AUTHORING_STOP_RE = re.compile(
    r"<!-- flywheel-authoring-stop stage=(requirements|outlines|stories)"
    r" commit=[0-9a-f]{40} -->(?:\r?\n|$)"
)
_STAGE_TOTALS_RE = re.compile(r"\bstage_totals=(\{\S*\})(?=\s|$)")
_MARKER_STAGE_RE = re.compile(r"\bstage=([a-z]+)(?=\s|$)")
_REFUTATION_VERDICTS_RE = re.compile(
    r"\r?\nrefutation: \d+ new finding\(s\), (\d+) addressed, (\d+) standing\."
)


def _stage_totals(marker: re.Match[str] | None) -> dict[str, JsonValue]:
    match = _STAGE_TOTALS_RE.search(marker["attrs"]) if marker else None
    if match is None:
        return {}
    try:
        return _as_dict(json.loads(match[1]))
    except json.JSONDecodeError:
        return {}


def _stage_cost(totals: SidecarDoc) -> int | float | None:
    value = totals.get("cost_usd")
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _filing_comments(path: str, fetch: JsonFetcher) -> list[JsonValue] | None:
    comments: list[JsonValue] = []
    page = 1
    while True:
        items = fetch(path if page == 1 else f"{path}?page={page}")
        if not isinstance(items, list):
            return None
        comments.extend(items)
        if len(items) < 100:
            return comments
        page += 1


def _authoring_outcomes_for_pr(
    pr_number: int, repo_slug: str, fetch: JsonFetcher
) -> tuple[SidecarDoc | None, int | None]:
    """Whole filing-PR stage totals and PR-wide second-review comment count."""
    comments = _filing_comments(f"repos/{repo_slug}/issues/{pr_number}/comments", fetch)
    if comments is None:
        return None, None
    stops: dict[str, int] = {}
    second_review = 0
    sticky = ""
    for comment in comments:
        entry = _as_dict(comment)
        body = _as_str(entry.get("body")) or ""
        stop = _AUTHORING_STOP_RE.match(body)
        if stop is not None:
            stage = stop[1]
            stops[stage] = stops.get(stage, 0) + 1
        second_review += body.startswith("second-review:")
        if (
            not sticky
            and body.startswith(REVIEW_MARKER_PREFIX)
            and _as_dict(entry.get("user")).get("login") == REVIEW_COMMENT_AUTHOR
        ):
            sticky = body

    review = _stage_totals(_REVIEW_MARKER_RE.match(sticky))
    refutation_marker = _REFUTATION_MARKER_RE.search(sticky)
    refutation = _stage_totals(refutation_marker)
    verdict_stage = (
        _MARKER_STAGE_RE.search(refutation_marker["attrs"]) if refutation_marker else None
    )
    verdicts = (
        _REFUTATION_VERDICTS_RE.match(sticky, refutation_marker.end())
        if refutation_marker
        else None
    )
    stages: SidecarDoc = {}
    for stage in _AUTHORING_STAGES:
        reviewed = _as_dict(review.get(stage))
        refuted = _as_dict(refutation.get(stage))
        if not (reviewed or refuted or stage in stops):
            continue
        findings = (_as_int(reviewed.get("findings")), _as_int(refuted.get("findings")))
        counts: SidecarDoc = {
            "review_runs": _as_int(reviewed.get("runs")),
            "review_cost_usd": _stage_cost(reviewed),
            "refutation_rounds": _as_int(refuted.get("rounds")),
            "refutation_cost_usd": _stage_cost(refuted),
            "findings_raised": sum(n for n in findings if n is not None)
            if findings != (None, None)
            else None,
            "lead_returns": stops[stage] - 1 if stage in stops else None,
        }
        if verdict_stage and verdict_stage[1] == stage and verdicts:
            counts["findings_addressed"] = int(verdicts[1])
            counts["findings_standing"] = int(verdicts[2])
        stages[stage] = counts
    return stages or None, second_review


def memoized_fetcher(fetch: JsonFetcher) -> JsonFetcher:
    """*fetch* reading each path once, so the review and refutation reads share it."""
    cache: dict[str, JsonValue | None] = {}

    def cached(path: str) -> JsonValue | None:
        if path not in cache:
            cache[path] = fetch(path)
        return cache[path]

    return cached


def derive_authoring_outcomes(
    story_path: Path, stories_root: Path, repo_slug: str, fetch: JsonFetcher, *, repo_root: Path
) -> tuple[SidecarDoc | None, int | None]:
    filing_sha = find_filing_commit(story_path, stories_root, repo_root=repo_root)
    filing_pr = derive_pr_number(filing_sha, repo_slug, fetch) if filing_sha else None
    if filing_pr is None:
        return None, None
    return _authoring_outcomes_for_pr(filing_pr, repo_slug, fetch)


def find_filing_commit(story_path: Path, stories_root: Path, *, repo_root: Path) -> str | None:
    """SHA of the commit that first added *story_path*, or None without history."""
    pathspecs = _story_history_paths(story_path, stories_root)
    log = _git(["log", "--reverse", "--diff-filter=A", "--format=%H", "--", *pathspecs], repo_root)
    shas = log.split() if log else []
    return shas[0] if shas else None


def _is_story_file(filename: str, stories_root: Path) -> bool:
    path = Path(filename)
    root = stories_root.as_posix().strip("/")
    if not filename.startswith(f"{root}/") or path.suffix != ".md":
        return False
    return path.name != "epic.md" and _JIRA_KEY_NAME_RE.match(path.stem) is None


_JIRA_KEY_NAME_RE = re.compile(r"^[A-Z][A-Z0-9]*-\d+$")


def _story_files_in(files: JsonValue | None, stories_root: Path) -> int:
    count = 0
    for changed in _as_list(files):
        entry = _as_dict(changed)
        filename = _as_str(entry.get("filename"))
        if _as_str(entry.get("status")) == "added" and filename:
            count += 1 if _is_story_file(filename, stories_root) else 0
    return count


def story_files_added(
    pr_number: int, repo_slug: str, fetch: JsonFetcher, stories_root: Path
) -> int:
    """How many story files *pr_number* added (epic markers excluded)."""
    return _story_files_in(fetch(f"repos/{repo_slug}/pulls/{pr_number}/files"), stories_root)


# GitHub's search answers one page; the fetcher asks for 100 items.
FILING_SEARCH_PAGE_SIZE = 100
BILLING_DAY_OFFSET_SECONDS = 8 * 3600
_DAY_SECONDS = 86400


def filing_search_path(repo_slug: str, session_id: str) -> str:
    """GitHub issue-search path for the PRs of *repo_slug* whose body holds *session_id*."""
    query = f"repo:{repo_slug} is:pr in:body {_bare_session_id(session_id)}"
    return f"search/issues?q={quote_plus(query)}"


class Filing(NamedTuple):
    """A merged PR that names a session and added a story file, and when it was opened."""

    number: int
    created_at: datetime


def find_session_filings(
    session_id: str,
    filing_pr: int,
    repo_slug: str,
    fetch: JsonFetcher,
    stories_root: Path,
) -> list[Filing]:
    """Every filing of *session_id* in *repo_slug*, oldest first (METH-224).

    One GitHub issue search over PR bodies (:func:`filing_search_path`), which
    matches the id inside a session link. A result is a filing when
    :func:`session_ids_in_pr_body` names the session in its body, it was merged
    and :func:`story_files_added`'s rules count a story file in it. Raises
    :class:`AuthoringDivisionUnavailableError` when the search fails or cannot be
    confirmed complete: no readable answer, ``incomplete_results`` not false,
    fewer items than ``total_count`` (a short page), *filing_pr* missing from the
    results, or a candidate without a readable ``created_at`` or files list.
    """
    bare = _bare_session_id(session_id)

    def unconfirmed(reason: str) -> AuthoringDivisionUnavailableError:
        return AuthoringDivisionUnavailableError(
            session_id, f"the search for its filings {reason}"
        )

    page = fetch(filing_search_path(repo_slug, bare))
    if not isinstance(page, dict):
        raise unconfirmed("failed (no readable GitHub search response)")
    if page.get("incomplete_results") is not False:
        raise unconfirmed("is incomplete (GitHub reported incomplete_results)")
    items = _as_list(page.get("items"))
    total = _as_int(page.get("total_count"))
    if total is None or total != len(items) or total > FILING_SEARCH_PAGE_SIZE:
        raise unconfirmed(f"is incomplete ({len(items)} of {total} results returned)")
    filings: list[Filing] = []
    seen: set[int] = set()
    for item in items:
        entry = _as_dict(item)
        number = _as_int(entry.get("number"))
        if number is None:
            raise unconfirmed("returned a result without a PR number")
        seen.add(number)
        if bare not in {
            _bare_session_id(s) for s in session_ids_in_pr_body(_as_str(entry.get("body")))
        }:
            continue
        if not _as_str(_as_dict(entry.get("pull_request")).get("merged_at")):
            continue
        files = fetch(f"repos/{repo_slug}/pulls/{number}/files")
        if not isinstance(files, list):
            raise unconfirmed(f"could not read the files of PR #{number}")
        if number != filing_pr and _story_files_in(files, stories_root) < 1:
            continue
        created = _parse_ts(entry.get("created_at"))
        if created is None:
            raise unconfirmed(f"returned PR #{number} without a created_at")
        filings.append(Filing(number, created))
    if filing_pr not in seen or filing_pr not in {f.number for f in filings}:
        raise unconfirmed(f"did not return the filing PR #{filing_pr}")
    return sorted(filings, key=lambda f: (f.created_at, f.number))


def billing_day(moment: datetime | int) -> int:
    """Index of the Devin billing day (starting 08:00 UTC) holding *moment* (Unix seconds)."""
    seconds = int(moment.timestamp()) if isinstance(moment, datetime) else moment
    return (seconds - BILLING_DAY_OFFSET_SECONDS) // _DAY_SECONDS


def _billing_day_label(day: int) -> str:
    start = day * _DAY_SECONDS + BILLING_DAY_OFFSET_SECONDS
    return datetime.fromtimestamp(start, UTC).date().isoformat()


def divide_session_days(
    session_id: str, filings: list[Filing], filing_pr: int, days: DailyConsumption
) -> AuthoringRead:
    """*filing_pr*'s billing-day share of a session's ``consumption_by_date`` (METH-224).

    The filing takes the entries after the previous distinct filing day up to and
    including its own (the first filing: every entry up to its day), shared
    equally with filings opened on the same billing day. Entries after the last
    filing's day are charged to no filing. A window adding up to zero raises
    :class:`AuthoringDivisionUnavailableError`.
    """
    filing_days = sorted({billing_day(f.created_at) for f in filings})
    own = billing_day(next(f.created_at for f in filings if f.number == filing_pr))
    index = filing_days.index(own)
    after = filing_days[index - 1] if index else None
    taken = [
        (billing_day(date), acus)
        for date, acus in days.entries
        if billing_day(date) <= own and (after is None or billing_day(date) > after)
    ]
    last = filing_days[-1]
    uncharged = sorted({billing_day(d) for d, _ in days.entries if billing_day(d) > last})
    window = sum(acus for _day, acus in taken)
    if window == 0:
        raise AuthoringDivisionUnavailableError(
            session_id, f"its billing-day window for PR #{filing_pr} adds up to zero"
        )
    sharing = sum(1 for f in filings if billing_day(f.created_at) == own)

    def labels(day_indexes: list[int]) -> str:
        return ", ".join(_billing_day_label(d) for d in day_indexes) or "none"

    detail = (
        f"{days.source}, divided by billing day: filings "
        f"{', '.join(f'#{f.number}' for f in filings)}; took "
        f"{labels(sorted({d for d, _ in taken}))}"
        f"{f' shared by {sharing}' if sharing > 1 else ''}; uncharged {labels(uncharged)}"
    )
    return AuthoringRead(window / sharing, detail)


def derive_authoring_cost(
    story_path: Path,
    stories_root: Path,
    repo_slug: str,
    fetch: JsonFetcher,
    *,
    repo_root: Path,
    session_acus: Callable[[str], dict[str, float] | None],
    session_read: Callable[[str], AuthoringRead | float] | None = None,
    session_days: Callable[[str], DailyConsumption] | None = None,
) -> tuple[float | None, int | None]:
    """The story's share of its filing PR's Devin sessions' ACUs, and their count.

    The sessions are the union of those linked in the filing PR's description,
    each read through *session_read* (the implementation session's endpoint), and
    those *session_acus* ties to the PR; a session found both ways counts once, at
    its individual read (or the consumption read a refused one falls back to). Shared
    over the story files the filing PR added, like :func:`derive_review_cost`; the
    cost line names each counted session and the read its ACUs came from.
    ``(None, None)``, with the reason logged, without a filing commit, a filing PR,
    a successful list walk, or any session. A named session without a cost raises
    :class:`AuthoringSessionUnreadableError`.

    With *session_days* as well, each named session's filings are found first
    (:func:`find_session_filings`): one filing is read through *session_read* as
    above; more than one is charged this filing's billing-day share of the
    session's ``consumption_by_date`` (:func:`divide_session_days`, METH-224).
    A search that cannot be confirmed or a division that cannot be computed
    raises :class:`AuthoringDivisionUnavailableError`.
    """

    def null(reason: str) -> tuple[None, None]:
        logger.info("Authoring cost for %s is null: %s", story_path, reason)
        return None, None

    filing_sha = find_filing_commit(story_path, stories_root, repo_root=repo_root)
    if filing_sha is None:
        return null("no filing commit")
    filing_pr = derive_pr_number(filing_sha, repo_slug, fetch)
    if filing_pr is None:
        return null(f"no filing PR for commit {filing_sha}")
    pr_url = f"https://github.com/{repo_slug}/pull/{filing_pr}"
    named = session_ids_in_pr_body(
        _as_str(_as_dict(fetch(f"repos/{repo_slug}/pulls/{filing_pr}")).get("body"))
    )
    read: dict[str, AuthoringRead] = {}
    if session_read is not None:
        for session_id in named:
            try:
                filings = (
                    find_session_filings(session_id, filing_pr, repo_slug, fetch, stories_root)
                    if session_days is not None
                    else []
                )
                value: AuthoringRead | float
                if session_days is not None and len(filings) > 1:
                    value = divide_session_days(
                        session_id, filings, filing_pr, session_days(session_id)
                    )
                else:
                    value = session_read(session_id)
            except AuthoringDivisionUnavailableError as exc:
                exc.filing_pr = pr_url
                null(f"session {session_id} named in {pr_url} cannot be divided ({exc.reason})")
                raise
            except AuthoringSessionUnreadableError as exc:
                exc.filing_pr = pr_url
                null(f"failed read of session {session_id} named in {pr_url} ({exc})")
                raise
            if not isinstance(value, AuthoringRead):
                value = AuthoringRead(value, SOURCE_SESSION_READ)
            read[_bare_session_id(session_id)] = value
    listed = session_acus(pr_url)
    if listed is None:
        return null(f"failed read of the Devin session list for {pr_url}")
    sessions = dict(read)
    for sid, acus in listed.items():
        sessions.setdefault(_bare_session_id(sid), AuthoringRead(acus, SOURCE_SESSION_LIST))
    if not sessions:
        return null(f"no session named in or listed for {pr_url}")
    share = max(story_files_added(filing_pr, repo_slug, fetch, stories_root), 1)
    logger.info(
        "Authoring cost for %s: %d session(s) from %s (%d named, %d listed), shared over %d: %s",
        story_path,
        len(sessions),
        pr_url,
        len(read),
        len(listed),
        share,
        ", ".join(f"{sid} {r.acus} ({r.source})" for sid, r in sessions.items()),
    )
    return round(sum(r.acus for r in sessions.values()) / share, 2), len(sessions)


def implementation_session_acus(
    content: str,
    session_id: str,
    notes_acus: float,
    session_acus: Callable[[str], dict[str, float] | None],
) -> float:
    """Sum of every session tied to the notes' ``implementation_pr``, plus the notes session.

    Without an ``implementation_pr``, or when the lookup fails, the notes
    session's ACUs as before.
    """
    implementation = implementation_pr_from_content(content)
    if implementation is None:
        return notes_acus
    repo_slug, number = implementation
    sessions = session_acus(f"https://github.com/{repo_slug}/pull/{number}")
    if sessions is None:
        return notes_acus
    counted = dict(sessions)
    counted.setdefault(_bare_session_id(session_id), notes_acus)
    return round(sum(counted.values()), 2)


AuthoringDeriver = Callable[[Path], tuple[float | None, int | None]]


def build_authoring_deriver(
    environ: dict[str, str],
    session_acus: Callable[[str], dict[str, float] | None],
    *,
    stories_dir: str = DEFAULT_STORIES_DIR,
    repo_root: Path | None = None,
    session_read: Callable[[str], AuthoringRead | float] | None = None,
    session_days: Callable[[str], DailyConsumption] | None = None,
) -> AuthoringDeriver | None:
    """Build a ``story path -> (authoring_acus, authoring_sessions)`` deriver.

    None when ``GITHUB_TOKEN`` or ``GITHUB_REPOSITORY`` is unset; the sidecar's
    authoring fields then stay null.
    """
    token = environ.get("GITHUB_TOKEN", "").strip()
    repo_slug = environ.get("GITHUB_REPOSITORY", "").strip()
    if not token or not repo_slug:
        logger.info("Sidecar authoring cost is disabled: GITHUB_TOKEN or GITHUB_REPOSITORY unset.")
        return None
    api_root = environ.get("GITHUB_API_URL", "").strip() or DEFAULT_GITHUB_API_ROOT
    fetch = memoized_fetcher(build_github_fetcher(token, api_root=api_root))
    root = repo_root if repo_root is not None else Path.cwd()
    stories_root = Path(stories_dir)

    def derive(story_path: Path) -> tuple[float | None, int | None]:
        return derive_authoring_cost(
            story_path,
            stories_root,
            repo_slug,
            fetch,
            repo_root=root,
            session_acus=session_acus,
            session_read=session_read,
            session_days=session_days,
        )

    return derive


def derive_review_cost(
    story_path: Path,
    stories_root: Path,
    repo_slug: str,
    fetch: JsonFetcher,
    *,
    repo_root: Path,
    implementation: tuple[str, int] | None,
) -> tuple[float | None, int | None]:
    """``(review_cost_usd, review_runs)`` for one story; ``(None, None)`` without a marker.

    The implementation PR's recorded cost plus the story's share of its filing PR's —
    the filing PR's cost divided by the story files it added. Runs are whole runs: a
    filing PR's runs count in full for every story it filed.
    """
    costs: list[float] = []
    runs = 0
    if implementation is not None:
        recorded = review_cost_for_pr(implementation[1], implementation[0], fetch)
        if recorded is not None:
            costs.append(recorded.cost_usd)
            runs += recorded.runs
    filing_sha = find_filing_commit(story_path, stories_root, repo_root=repo_root)
    filing_pr = derive_pr_number(filing_sha, repo_slug, fetch) if filing_sha else None
    if filing_pr is not None and (repo_slug, filing_pr) != implementation:
        recorded = review_cost_for_pr(filing_pr, repo_slug, fetch)
        if recorded is not None:
            share = max(story_files_added(filing_pr, repo_slug, fetch, stories_root), 1)
            costs.append(recorded.cost_usd / share)
            runs += recorded.runs
    if not costs:
        return None, None
    return round(sum(costs), 4), runs


def derive_refutation_cost(
    story_path: Path,
    stories_root: Path,
    repo_slug: str,
    fetch: JsonFetcher,
    *,
    repo_root: Path,
    implementation: tuple[str, int] | None,
) -> tuple[float | None, int | None]:
    """``(refutation_cost_usd, refutation_runs)``; ``(None, None)`` without a marker.

    The same attribution as :func:`derive_review_cost`: the implementation PR's
    recorded cost plus the story's share of its filing PR's (cost divided by the
    story files it added), the filing PR's runs counted in full for every story it
    filed. The refuter runs only on filing PRs today, so the implementation-PR term
    is normally None.
    """
    costs: list[float] = []
    runs = 0
    if implementation is not None:
        recorded = refutation_cost_for_pr(implementation[1], implementation[0], fetch)
        if recorded is not None:
            costs.append(recorded.cost_usd)
            runs += recorded.runs
    filing_sha = find_filing_commit(story_path, stories_root, repo_root=repo_root)
    filing_pr = derive_pr_number(filing_sha, repo_slug, fetch) if filing_sha else None
    if filing_pr is not None and (repo_slug, filing_pr) != implementation:
        recorded = refutation_cost_for_pr(filing_pr, repo_slug, fetch)
        if recorded is not None:
            share = max(story_files_added(filing_pr, repo_slug, fetch, stories_root), 1)
            costs.append(recorded.cost_usd / share)
            runs += recorded.runs
    if not costs:
        return None, None
    return round(sum(costs), 4), runs


# The typed prefixes a ``drift_events`` entry begins with (story format 1.8.0);
# anything else counts as ``untyped``.
DRIFT_EVENT_TYPES = (
    "file_scope_drift",
    "estimate_overrun",
    "ambiguity_escalation",
    "ci_repeat_fail",
    "ac_verification_fail",
)
UNTYPED_DRIFT_EVENT = "untyped"


def count_drift_events(entries: list[str]) -> dict[str, int]:
    """Every drift type plus ``untyped``, each with how many *entries* it prefixes."""
    counts = dict.fromkeys((*DRIFT_EVENT_TYPES, UNTYPED_DRIFT_EVENT), 0)
    for entry in entries:
        text = entry.lstrip() if isinstance(entry, str) else ""
        kind = next((t for t in DRIFT_EVENT_TYPES if text.startswith(f"{t}: ")), None)
        counts[kind or UNTYPED_DRIFT_EVENT] += 1
    return counts


def derive_drift_events_by_type(content: str | None) -> dict[str, int] | None:
    """The story's typed drift counts, or None without a readable ``drift_events`` list."""
    fields = post_exec_fields(content) if content is not None else None
    entries = fields.get("drift_events") if fields is not None else None
    if not isinstance(entries, list):
        return None
    return count_drift_events(entries)


def implementation_pr_from_content(
    content: str,
    *,
    story_path: Path | None = None,
) -> tuple[str, int] | None:
    """Read and parse the post-execution ``implementation_pr`` URL."""
    fields = post_exec_fields(content)
    value = fields.get("implementation_pr") if fields is not None else None
    if not isinstance(value, str):
        logger.info(
            "outcomes: implementation_pr is missing or not a string in %s",
            story_path if story_path is not None else "<unknown story>",
        )
        return None
    match = _IMPLEMENTATION_PR_URL_RE.fullmatch(value.strip())
    if match is None:
        logger.info(
            "outcomes: implementation_pr is not a GitHub PR URL in %s",
            story_path if story_path is not None else "<unknown story>",
        )
        return None
    return f"{match.group('owner')}/{match.group('repo')}", int(match.group("number"))


# ``jira_key -> when it first entered Ready for AI agent`` (None: never, or unknown).
ReadyEnteredReader = Callable[[str], datetime | None]


def ready_entered_reader(client: JiraClient) -> ReadyEnteredReader:
    """A reader over *client*'s changelog; a failed read is logged and reads None."""

    def ready_entered(jira_key: str) -> datetime | None:
        try:
            return client.status_entered_at(jira_key, STATUS_NAME_READY_FOR_AGENT)
        except Exception as exc:  # noqa: BLE001 — enrichment never fails the writeback
            logger.warning("Could not read the Jira changelog for %s: %s", jira_key, exc)
            return None

    return ready_entered


def derive_ready_to_merge_hours(
    content: str | None,
    merged_at: str | None,
    ready_entered: ReadyEnteredReader | None,
) -> float | None:
    """Hours from the story's first ``Ready for AI agent`` transition to *merged_at*."""
    merged = _parse_ts(merged_at)
    jira_key = jira_key_from_content(content) if content is not None else None
    if ready_entered is None or merged is None or jira_key is None:
        return None
    ready_at = ready_entered(jira_key)
    if ready_at is None:
        return None
    if ready_at.tzinfo is None:
        ready_at = ready_at.replace(tzinfo=UTC)
    return round((merged - ready_at).total_seconds() / 3600, 2)


def derive_story_outcomes(
    story_path: Path,
    stories_root: Path,
    repo_slug: str,
    fetch: JsonFetcher,
    *,
    repo_root: Path,
    ready_entered: ReadyEnteredReader | None = None,
) -> SidecarDoc | None:
    """The sidecar ``outcomes`` block for *story_path*, or None when unlinkable."""
    run_fetch = fetch
    fetch = memoized_fetcher(fetch)
    try:
        content = story_path.read_text(encoding="utf-8")
    except OSError as exc:
        logger.info("outcomes: could not read story %s: %s", story_path, exc)
        content = None

    if content is not None:
        implementation_pr = implementation_pr_from_content(content, story_path=story_path)
        if implementation_pr is not None:
            implementation_slug, implementation_number = implementation_pr
            pull: dict[str, JsonValue] | None = None
            if implementation_slug != repo_slug:
                implementation_url = (
                    f"https://github.com/{implementation_slug}/pull/{implementation_number}"
                )
                pull = _as_dict(
                    fetch(f"repos/{implementation_slug}/pulls/{implementation_number}")
                )
                if not pull:
                    logger.warning(
                        "outcomes: implementation PR %s for story %s is unreadable "
                        "(404/403 or another unavailable response)",
                        implementation_url,
                        story_path,
                    )
                    return None
            # The ci.yml fallback describes this checkout, so it applies only when
            # the implementation PR is in this repository.
            outcomes = derive_outcomes_for_pr(
                implementation_number,
                implementation_slug,
                fetch,
                pull=pull,
                required=resolve_required_checks(
                    implementation_slug,
                    run_fetch,
                    repo_root=repo_root if implementation_slug == repo_slug else None,
                ),
            )
            outcomes.review_cost_usd, outcomes.review_runs = derive_review_cost(
                story_path,
                stories_root,
                repo_slug,
                fetch,
                repo_root=repo_root,
                implementation=implementation_pr,
            )
            outcomes.refutation_cost_usd, outcomes.refutation_runs = derive_refutation_cost(
                story_path,
                stories_root,
                repo_slug,
                fetch,
                repo_root=repo_root,
                implementation=implementation_pr,
            )
            outcomes.drift_events_by_type = derive_drift_events_by_type(content)
            outcomes.ready_to_merge_hours = derive_ready_to_merge_hours(
                content, outcomes.merged_at, ready_entered
            )
            outcomes.authoring_stages, outcomes.second_review_findings = derive_authoring_outcomes(
                story_path, stories_root, repo_slug, fetch, repo_root=repo_root
            )
            return {**outcomes.as_payload(), "source": "implementation_pr"}

    commit_sha = find_notes_commit(story_path, stories_root, repo_root=repo_root)
    if commit_sha is None:
        return None
    pr_number = derive_pr_number(commit_sha, repo_slug, fetch)
    if pr_number is None:
        return None
    outcomes = derive_outcomes_for_pr(
        pr_number,
        repo_slug,
        fetch,
        required=resolve_required_checks(repo_slug, run_fetch, repo_root=repo_root),
    )
    outcomes.review_cost_usd, outcomes.review_runs = derive_review_cost(
        story_path,
        stories_root,
        repo_slug,
        fetch,
        repo_root=repo_root,
        implementation=(repo_slug, pr_number),
    )
    outcomes.refutation_cost_usd, outcomes.refutation_runs = derive_refutation_cost(
        story_path,
        stories_root,
        repo_slug,
        fetch,
        repo_root=repo_root,
        implementation=(repo_slug, pr_number),
    )
    outcomes.drift_events_by_type = derive_drift_events_by_type(content)
    outcomes.ready_to_merge_hours = derive_ready_to_merge_hours(
        content, outcomes.merged_at, ready_entered
    )
    outcomes.authoring_stages, outcomes.second_review_findings = derive_authoring_outcomes(
        story_path, stories_root, repo_slug, fetch, repo_root=repo_root
    )
    return {**outcomes.as_payload(), "source": "notes_commit"}


OutcomesDeriver = Callable[[Path], SidecarDoc | None]


def build_outcomes_deriver(
    environ: dict[str, str],
    *,
    stories_dir: str = DEFAULT_STORIES_DIR,
    repo_root: Path | None = None,
) -> OutcomesDeriver | None:
    """Build a ``story path -> outcomes block`` deriver, or None when unconfigured.

    Needs a GitHub token and the repo slug — both present in the populate
    workflow's environment. Absent them the sidecar's ``outcomes`` stays null and
    the ACU backfill and retire sweep behave exactly as before.
    """
    token = environ.get("GITHUB_TOKEN", "").strip()
    repo_slug = environ.get("GITHUB_REPOSITORY", "").strip()
    if not token or not repo_slug:
        missing = [
            name
            for name, value in (("GITHUB_TOKEN", token), ("GITHUB_REPOSITORY", repo_slug))
            if not value
        ]
        logger.info(
            "Sidecar outcome derivation is disabled: %s unset. The ACU backfill is unaffected "
            "and the sidecar's outcomes block stays null.",
            ", ".join(missing),
        )
        return None
    api_root = environ.get("GITHUB_API_URL", "").strip() or DEFAULT_GITHUB_API_ROOT
    fetch = build_github_fetcher(token, api_root=api_root)
    root = repo_root if repo_root is not None else Path.cwd()
    stories_root = Path(stories_dir)
    ready_entered = build_ready_entered_reader(environ)

    def derive(story_path: Path) -> SidecarDoc | None:
        return derive_story_outcomes(
            story_path,
            stories_root,
            repo_slug,
            fetch,
            repo_root=root,
            ready_entered=ready_entered,
        )

    return derive


def build_ready_entered_reader(environ: dict[str, str]) -> ReadyEnteredReader | None:
    """The changelog reader behind ``ready_to_merge_hours``, or None when Jira is unconfigured.

    Shares the done-tier sweep's Jira credentials; without them every
    ``ready_to_merge_hours`` stays null and nothing else changes.
    """
    required = ("JIRA_CLOUD_ID", "JIRA_OAUTH_CLIENT_ID", "JIRA_OAUTH_CLIENT_SECRET")
    missing = [name for name in required if not environ.get(name, "").strip()]
    if len(missing) == len(required):
        logger.info(
            "ready_to_merge_hours stays null: Jira credentials not configured (%s unset).",
            ", ".join(missing),
        )
        return None
    if missing:
        # Partial wiring is a misconfiguration, not an opt-out (see
        # build_terminal_status_reader) — annotate the run.
        logger.warning(
            "::warning::ready_to_merge_hours stays null on INCOMPLETE Jira configuration: "
            "%s unset while the rest of {%s} is present.",
            ", ".join(missing),
            ", ".join(required),
        )
        return None
    try:
        auth = resolve_jira_auth_config(environ, dry_run=False)
    except (ValueError, requests.RequestException) as exc:
        logger.warning("ready_to_merge_hours stays null: Jira auth failed (%s).", exc)
        return None
    return ready_entered_reader(
        JiraClient(
            base_url=auth.base_url,
            project_key="",
            oauth_access_token=auth.oauth_access_token,
        )
    )


def publish_metrics_pages(stories_dir: str, *, repo_root: Path | None = None) -> list[Path]:
    """Regenerate ``docs/metrics/``; a failure is logged and never fails the writeback."""
    try:
        return write_metrics_pages(repo_root or Path.cwd(), stories_dir=stories_dir)
    except Exception as exc:  # noqa: BLE001 — published metrics are enrichment
        logger.warning("Could not write the metrics pages: %s", exc)
        return []


class ScanResult(list[PopulateResult]):
    """The files a scan populated, plus the sessions it could not read.

    A list of :class:`PopulateResult` so existing callers are unchanged;
    ``unreadable`` holds ``(story path, session id)`` for every 403, and
    ``authoring_unreadable`` holds ``(story path, session id, outcome)`` for
    every filing-PR session without a cost (``HTTP 403``, ``zero consumption response``…).
    """

    def __init__(self) -> None:
        super().__init__()
        self.unreadable: list[tuple[Path, str]] = []
        self.authoring_unreadable: list[tuple[Path, str, str]] = []


def scan_and_populate(
    story_path_pattern: str,
    api_token: str,
    org_id: str,
    *,
    dry_run: bool = False,
    api_root: str = DEFAULT_DEVIN_API_ROOT,
    outcomes_deriver: OutcomesDeriver | None = None,
    authoring_deriver: AuthoringDeriver | None = None,
) -> ScanResult:
    """Scan story files and populate agent_acus from Devin API.

    Returns a :class:`ScanResult`: a PopulateResult for each file that was
    updated, and on ``unreadable`` every story whose session answered 403.

    *outcomes_deriver* supplies the sidecar's flow outcomes when the GitHub
    credentials are wired (:func:`build_outcomes_deriver`); absent it the block is
    written as null. *authoring_deriver* supplies the sidecar's authoring cost
    (:func:`build_authoring_deriver`); absent it both fields are null.

    With an ``implementation_pr`` in the notes, ``agent_acus`` is the sum over
    every Devin session tied to that PR plus the notes session (METH-213).
    """
    results = ScanResult()

    def pr_sessions(pr_url: str) -> dict[str, float] | None:
        return fetch_pr_session_acus(pr_url, api_token, org_id, api_root)

    files = sorted(glob.glob(story_path_pattern, recursive=True))
    logger.info("Scanning %d story files matching %s", len(files), story_path_pattern)

    for filepath in files:
        with open(filepath, encoding="utf-8") as f:
            content = f.read()

        if not needs_population(content):
            continue

        session_id = extract_session_id(content)
        if not session_id:
            if _SESSION_URL_FIELD_RE.search(content):
                logger.info(
                    "Skipping %s: agent_session_url field present but URL did not "
                    "match supported /sessions/<id> format",
                    filepath,
                )
            else:
                logger.info("Skipping %s: no agent_session_url found", filepath)
            continue

        try:
            session_data = fetch_session_data_from_devin(
                session_id,
                api_token,
                org_id,
                api_root,
            )
        except SessionUnreadableError as exc:
            print(
                f"::warning::{filepath}: session {session_id} is not readable by the ACU "
                f"token (HTTP {exc.status_code}) \u2014 its creating principal is likely gone "
                "(defect DFCT-20261025); agent_acus stays pending; write "
                "agent_acus: unrecoverable to stop retrying"
            )
            results.unreadable.append((Path(filepath), session_id))
            continue
        if session_data is None:
            logger.warning(
                "Skipping %s: could not fetch ACUs for session %s",
                filepath,
                session_id,
            )
            continue

        acus = implementation_session_acus(content, session_id, session_data.acus, pr_sessions)
        new_content, action = rewrite_acus(content, acus)
        if not action:
            continue

        # Best-effort status capture (task #87). Status is informational; if the
        # API response omits it (legacy sessions, partial payloads) we still
        # write the ACU value and skip the status field rather than failing.
        status_action = ""
        if session_data.status is not None:
            new_content, status_action = rewrite_status(new_content, session_data.status)

        story_path = Path(filepath)
        sidecar_path = ""
        if not dry_run:
            with open(filepath, "w", encoding="utf-8", newline="\n") as f:
                f.write(new_content)
            # The writeback is the last moment the story file is edited, so it is
            # also where the completion sidecar's process stamps are captured
            # (METH-77). Sidecars are populator-owned; nothing reads them as a
            # precondition, so a failure here must not lose the ACU writeback.
            try:
                authoring_acus, authoring_sessions = _derive_authoring(
                    authoring_deriver, story_path
                )
            except AuthoringSessionUnreadableError as exc:
                print(
                    f"::warning::{filepath}: authoring session {exc.session_id} named in "
                    f"{exc.filing_pr or 'the filing PR'} {exc.outcome}; "
                    "authoring_acus and authoring_sessions are written as null"
                )
                results.authoring_unreadable.append((story_path, exc.session_id, exc.summary))
                authoring_acus, authoring_sessions = None, None
            except AuthoringDivisionUnavailableError as exc:
                print(
                    f"::warning::{filepath}: authoring session {exc.session_id} named in "
                    f"{exc.filing_pr or 'the filing PR'} files more than once and cannot be "
                    f"divided by billing day: {exc.reason}; authoring_acus and "
                    "authoring_sessions are written as null"
                )
                authoring_acus, authoring_sessions = None, None
            try:
                sidecar_path = str(
                    write_story_sidecar(
                        story_path,
                        build_sidecar_payload(
                            story_path,
                            new_content,
                            agent_acus=acus,
                            authoring_acus=authoring_acus,
                            authoring_sessions=authoring_sessions,
                            session_url=_session_url(new_content),
                            session_id=session_id,
                            session_status=session_data.status,
                            flywheel_version=read_flywheel_version(),
                            outcomes=_derive_outcomes(outcomes_deriver, story_path),
                        ),
                    )
                )
            except OSError as exc:
                logger.warning("Could not write the completion sidecar for %s: %s", filepath, exc)

        results.append(
            PopulateResult(
                path=filepath,
                session_id=session_id,
                acus=acus,
                action=action,
                status=session_data.status,
                status_action=status_action,
                sidecar_path=sidecar_path,
            )
        )
        if session_data.status is not None:
            logger.info(
                "Updated %s: agent_acus=%s (%s), agent_session_status=%s (%s)",
                filepath,
                acus,
                action,
                session_data.status,
                status_action or "no-op",
            )
        else:
            logger.info(
                "Updated %s: agent_acus=%s (%s); no status field in v3 response",
                filepath,
                acus,
                action,
            )

    return results


def _derive_authoring(
    deriver: AuthoringDeriver | None, story_path: Path
) -> tuple[float | None, int | None]:
    """Run *deriver* on *story_path*; any failure degrades to ``(None, None)``.

    An unreadable named session is re-raised so the scan can report it.
    """
    if deriver is None:
        return None, None
    try:
        return deriver(story_path)
    except (AuthoringSessionUnreadableError, AuthoringDivisionUnavailableError):
        raise
    except Exception as exc:  # noqa: BLE001 — enrichment never fails the writeback
        logger.warning("Could not derive authoring cost for %s: %s", story_path, exc)
        return None, None


def _derive_outcomes(deriver: OutcomesDeriver | None, story_path: Path) -> SidecarDoc | None:
    """Run *deriver* on *story_path*, degrading any failure to a null block.

    Outcome derivation reaches a third-party API and the local git history; it is
    audit enrichment, so nothing it can raise may cost the story its ACU
    writeback.
    """
    if deriver is None:
        return None
    try:
        return deriver(story_path)
    except Exception as exc:  # noqa: BLE001 — enrichment never fails the writeback
        logger.warning("Could not derive outcomes for %s: %s", story_path, exc)
        return None


def build_terminal_status_reader(
    environ: dict[str, str],
    *,
    project_key: str = "",
) -> Callable[[str], bool | None] | None:
    """Build a ``jira_key -> is-terminal`` reader, or None when Jira is unconfigured.

    Uses the single supported Jira auth path (OAuth client credentials against
    ``JIRA_CLOUD_ID``). Adopters that have not wired those secrets into the ACU
    workflow keep the pre-METH-68 behavior: no status read, so no done-tier
    moves. Individual read failures resolve to ``None`` (status unknown), which
    never moves a file.
    """
    required = ("JIRA_CLOUD_ID", "JIRA_OAUTH_CLIENT_ID", "JIRA_OAUTH_CLIENT_SECRET")
    missing = [name for name in required if not environ.get(name, "").strip()]
    if len(missing) == len(required):
        logger.info(
            "Done-tier story moves are disabled: Jira credentials not configured (%s unset). "
            "ACU backfill is unaffected.",
            ", ".join(missing),
        )
        return None
    if missing:
        # Partial wiring is not an opt-out: someone configured part of the
        # trio, so the silent skip would hide a misconfiguration rather than
        # honor a choice (2026-08-17 incident — an org-level variable the
        # workflow read as a secret left the sweep dark on a green run).
        logger.warning(
            "::warning::Done-tier story moves are disabled by INCOMPLETE Jira configuration: "
            "%s unset while the rest of {%s} is present. Set the missing value(s) to enable the "
            "sweep, or clear all three for the quiet ACU-only opt-out.",
            ", ".join(missing),
            ", ".join(required),
        )
        return None
    try:
        auth = resolve_jira_auth_config(environ, dry_run=False)
    except (ValueError, requests.RequestException) as exc:
        logger.warning("Done-tier story moves are disabled: Jira auth failed (%s).", exc)
        return None
    client = JiraClient(
        base_url=auth.base_url,
        project_key=project_key,
        oauth_access_token=auth.oauth_access_token,
    )
    cache: dict[str, bool | None] = {}

    def is_terminal(jira_key: str) -> bool | None:
        if jira_key not in cache:
            try:
                cache[jira_key] = client.get_issue_status_name(jira_key) in TERMINAL_STATUS_NAMES
            except Exception as exc:  # noqa: BLE001 — an unreadable status never moves a file
                logger.warning("Could not read Jira status for %s: %s", jira_key, exc)
                cache[jira_key] = None
        return cache[jira_key]

    return is_terminal


def run_done_move_sweep(
    story_path_pattern: str,
    stories_dir: str,
    environ: dict[str, str],
    *,
    dry_run: bool = False,
    outcomes_deriver: OutcomesDeriver | None = None,
) -> list[tuple[Path, Path]]:
    """Retire terminal, populated, epic-less stories into ``done/stories/``.

    Runs over every file the pattern matches — not only the files this run
    backfilled — so a story populated by an earlier run still retires once its
    ticket closes, and so a re-run against an already-retired corpus writes
    nothing.

    A story whose notes read ``agent_acus: unrecoverable`` and which has no
    sidecar gets one written just before it moves (:func:`write_unrecoverable_sidecar`),
    so it never reaches ``done/`` without one merely because its ACUs are unknown.
    """
    is_terminal = build_terminal_status_reader(environ)
    if is_terminal is None:
        return []
    stories_root = Path(stories_dir)
    files = [Path(p) for p in sorted(glob.glob(story_path_pattern, recursive=True))]

    def before_move(story_path: Path, content: str) -> None:
        write_unrecoverable_sidecar(story_path, content, outcomes_deriver)

    return sweep_story_done_moves(
        files,
        stories_root,
        is_terminal,
        repo_root=Path.cwd(),
        dry_run=dry_run,
        before_move=before_move,
    )


def write_unrecoverable_sidecar(
    story_path: Path,
    content: str,
    outcomes_deriver: OutcomesDeriver | None = None,
) -> Path | None:
    """Write the sidecar for a written-off story that has none; None otherwise.

    Only ``agent_acus: unrecoverable`` qualifies: pre-sidecar historical stories
    keep retiring without one. ``agent_acus`` and ``session_status`` are null —
    the session was never readable — and the executor fields come from the notes.
    """
    if not acus_unrecoverable(content) or sidecar_path_for(story_path).exists():
        return None
    try:
        return write_story_sidecar(
            story_path,
            build_sidecar_payload(
                story_path,
                content,
                agent_acus=None,
                session_url=_session_url(content),
                session_id=extract_session_id(content),
                session_status=None,
                flywheel_version=read_flywheel_version(),
                outcomes=_derive_outcomes(outcomes_deriver, story_path),
            ),
        )
    except OSError as exc:
        logger.warning("Could not write the completion sidecar for %s: %s", story_path, exc)
        return None


def main() -> int:
    """CLI entry point for populate-acus."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Populate agent_acus in story files from Devin API",
    )
    parser.add_argument(
        "--story-path-pattern",
        default="docs/stories/**/*.md",
        help="Glob pattern for story files (default: docs/stories/**/*.md)",
    )
    parser.add_argument(
        "--stories-dir",
        default=DEFAULT_STORIES_DIR,
        help=(
            "Relative path to the stories root, used as the base for done-tier "
            f"moves (default: {DEFAULT_STORIES_DIR})."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be changed without modifying files",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    api_token = os.environ.get("DEVIN_ENTERPRISE_ACU_TOKEN", "").strip()
    if not api_token:
        logger.error(
            "No ACU token found. Set DEVIN_ENTERPRISE_ACU_TOKEN \u2014 it is the only "
            "supported ACU credential."
        )
        return 1

    org_id = os.environ.get("DEVIN_ORG_ID", "")
    if not org_id:
        logger.error(
            "DEVIN_ORG_ID environment variable is required "
            "(the Devin organization ID; obtain from your service user setup "
            "or the Devin webapp settings)."
        )
        return 1

    api_root = resolve_devin_session_api_root()
    logger.info("Devin session API root: %s", api_root)

    outcomes_deriver = build_outcomes_deriver(dict(os.environ), stories_dir=args.stories_dir)
    authoring_deriver = build_authoring_deriver(
        dict(os.environ),
        lambda pr_url: fetch_pr_session_acus(pr_url, api_token, org_id, api_root),
        stories_dir=args.stories_dir,
        session_read=lambda sid: read_named_session_acus(sid, api_token, org_id, api_root),
        session_days=lambda sid: read_session_consumption_days(sid, api_token, org_id, api_root),
    )
    try:
        results = scan_and_populate(
            args.story_path_pattern,
            api_token,
            org_id,
            dry_run=args.dry_run,
            api_root=api_root,
            outcomes_deriver=outcomes_deriver,
            authoring_deriver=authoring_deriver,
        )
    except DevinAuthError as exc:
        # Before the done-tier sweep: nothing retires on a run whose ACU reads
        # are unauthenticated. The ::error:: prefix makes it a run annotation.
        print(
            f"::error::Devin session API rejected DEVIN_ENTERPRISE_ACU_TOKEN "
            f"(HTTP {exc.status_code}) at {exc.origin} \u2014 rotate the org secret, then "
            "re-run this workflow by hand; no story was populated and none was "
            "skipped as pending"
        )
        return 1

    # Done-tier sweep. Runs on every invocation (including runs that backfilled
    # nothing) so a story whose ticket closes after its ACU population still
    # retires, and rides the same writeback commit as the backfill above.
    moved = run_done_move_sweep(
        args.story_path_pattern,
        args.stories_dir,
        dict(os.environ),
        dry_run=args.dry_run,
        outcomes_deriver=outcomes_deriver,
    )

    # After every sidecar write and move, so the pages read this run's corpus and
    # ride the same writeback commit (the workflow's ``git add -A``).
    pages = [] if args.dry_run else publish_metrics_pages(args.stories_dir)
    for page in pages:
        print(f"Wrote metrics page {page}")

    unreadable: list[tuple[Path, str]] = list(getattr(results, "unreadable", []))
    authoring_unreadable: list[tuple[Path, str, str]] = list(
        getattr(results, "authoring_unreadable", [])
    )
    if not results and not moved and not unreadable and not authoring_unreadable:
        print("Nothing to do — all agent_acus fields already populated.")
        return 0

    if results:
        print(f"\nPopulated agent_acus for {len(results)} story file(s):")
        for r in results:
            if r.status is not None:
                print(
                    f"  {r.path}: acus={r.acus} ({r.action}), "
                    f"status={r.status} ({r.status_action})"
                )
            else:
                print(f"  {r.path}: acus={r.acus} ({r.action}), status=<absent>")

    if moved:
        print(f"\nRetired {len(moved)} story file(s) to the done tier:")
        for src, dst in moved:
            print(f"  {src} -> {dst}")

    if unreadable:
        print(f"\nCould not read the session for {len(unreadable)} story file(s) (HTTP 403):")
        for path, session_id in unreadable:
            print(f"  {path}: session {session_id}")
        # After the sweep and the pages: the run's work lands, then it goes red.
        print(
            f"::error::{len(unreadable)} session(s) unreadable \u2014 see warnings; "
            f"the run populated {len(results)} and retired {len(moved)} regardless"
        )

    if authoring_unreadable:
        print(
            f"\nCould not read a filing-PR session for {len(authoring_unreadable)} "
            "story file(s); their authoring fields are null:"
        )
        for path, session_id, summary in authoring_unreadable:
            print(f"  {path}: session {session_id} ({summary})")
        print(
            f"::error::{len(authoring_unreadable)} authoring session(s) unreadable \u2014 "
            f"see warnings; the run populated {len(results)} and retired {len(moved)} "
            "regardless"
        )

    if unreadable or authoring_unreadable:
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
