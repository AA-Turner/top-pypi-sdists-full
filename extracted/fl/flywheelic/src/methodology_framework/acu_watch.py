"""Hourly ACU watcher: enforce each in-flight story's ACU budget (METH-158).

For every open implementation PR (head branch ``<PROJECT_KEY>-<n>/<slug>``, key in the
title) the watcher reads the story file at the PR head, the Devin session it names, and
the ticket's labels, then acts through Jira (pickup spec § 8):

* ``acus_consumed >= SOFT_FLAG_RATIO x budget`` → label ``acu-soft-flag`` and comment;
* ``acus_consumed >= budget`` (any status) or, while the ticket is In Progress,
  ``now - created_at >= WALL_CLOCK_OVERRUN x estimate`` → label ``acu-cap``, transition to
  Blocked, comment with an @-mention of the project lead (METH-197: time In Review or
  Blocked is review latency, not executor time);
* a ticket carrying ``acu-cap`` that is no longer Blocked stays unblocked only when the
  story file on the default branch records ``acu_budget: <n>  # <reason>`` above the
  consumed figure; otherwise it is Blocked again.

Labels are read before acting, so reruns post nothing twice; the watcher never removes
``acu-soft-flag`` and removes ``acu-cap`` only through the recorded-override path. A
session read lower than the figure the watcher last recorded is stale and ignored.

A crash is not a pass (METH-195): an open-PR list the watcher could not read raises
:class:`WatchInputUnreadable`, and a session read that failed for any reason but "no such
session" is counted, so ``main`` evaluates every readable story and then exits 1 with one
``::error::`` line. An empty PR list and a story without an ``agent_session_url`` stay green.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import logging
import os
import re
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

import requests
import yaml

from methodology_framework.jira_auth import resolve_jira_auth_config
from methodology_framework.jira_client import JiraClient
from methodology_framework.jira_discovery import (
    STATUS_NAME_BLOCKED,
    STATUS_NAME_IN_PROGRESS,
    discover_project_lead_account_id,
)
from methodology_framework.jira_sync import _issue_comment_bodies
from methodology_framework.metrics_report import (
    default_acu_budget,
    load_story_records,
    read_acu_bindings,
)
from methodology_framework.populate_acus import (
    DEFAULT_DEVIN_API_ROOT,
    DevinAuthError,
    JsonFetcher,
    SessionData,
    SessionUnreadableError,
    build_github_fetcher,
    extract_session_id,
    parse_created_at,
)
from methodology_framework.story_parser import parse_acu_budget, parse_estimate_hours

__all__ = [
    "CAP_LABEL",
    "SOFT_FLAG_LABEL",
    "SOFT_FLAG_RATIO",
    "WALL_CLOCK_OVERRUN",
    "Action",
    "FailedRead",
    "InFlightStory",
    "IssueState",
    "SessionReadFailed",
    "WatchInputUnreadable",
    "WatchResult",
    "discover_in_flight",
    "evaluate",
    "main",
    "parse_created_at",
    "read_devin_session",
    "recorded_override",
    "resolve_budget",
    "run_watch",
]

logger = logging.getLogger(__name__)

SOFT_FLAG_RATIO = 0.75
WALL_CLOCK_OVERRUN = 3.0

SOFT_FLAG_LABEL = "acu-soft-flag"
CAP_LABEL = "acu-cap"
DEFAULT_BINDINGS_PATH = ".flywheel/playbook-bindings.yml"

_BRANCH_RE = re.compile(r"^(?P<key>[A-Z][A-Z0-9]*-\d+)/[^/\s]+$")
_FRONTMATTER_RE = re.compile(r"\A---[ \t]*\n(?P<body>.*?)\n---[ \t]*(?:\n|\Z)", re.DOTALL)
_OVERRIDE_RE = re.compile(r"^acu_budget:\s*(?P<n>\d+)\s*#\s*(?P<reason>\S.*?)\s*$", re.MULTILINE)
_RECORDED_ACUS_RES = (
    re.compile(r"ACU watch: (?P<acus>\d+(?:\.\d+)?) of \d+ ACUs"),
    re.compile(r"ACU watch: (?P<acus>\d+(?:\.\d+)?) ACUs against a budget"),
    re.compile(
        r"ACU watch: resumed without a recorded override.*consumed: (?P<acus>\d+(?:\.\d+)?)"
    ),
)


@dataclass(frozen=True)
class InFlightStory:
    """One open implementation PR and the story file at its head."""

    key: str
    pr_number: int
    branch: str
    head_sha: str
    story_path: str
    content: str


@dataclass
class IssueState:
    """What the watcher reads off a ticket before acting."""

    labels: set[str]
    status: str
    comments: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Action:
    """One Jira write the watcher would perform."""

    kind: str  # add_label | remove_label | block | comment
    key: str
    label: str = ""
    text: str = ""
    mention_lead: bool = False

    def describe(self) -> str:
        if self.kind in ("add_label", "remove_label"):
            return f"{self.key}: {self.kind} {self.label}"
        if self.kind == "block":
            return f"{self.key}: transition to {STATUS_NAME_BLOCKED}"
        mention = " (@project lead)" if self.mention_lead else ""
        return f"{self.key}: comment{mention}: {self.text}"


class WatchInputUnreadable(RuntimeError):
    """An input the whole run depends on could not be read — could-not-tell, not nothing-to-do."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class SessionReadFailed(SessionUnreadableError):
    """A session read failed for a reason other than HTTP 403 (status, transport, payload)."""

    def __init__(self, session_id: str, reason: str, url: str, status_code: int = 0) -> None:
        RuntimeError.__init__(self, f"Devin session {session_id} could not be read: {reason}")
        self.session_id = session_id
        self.status_code = status_code
        self.url = url


@dataclass(frozen=True)
class FailedRead:
    """A story whose session read failed — the watcher could not tell its consumption."""

    key: str
    session_id: str
    reason: str


class WatchResult(list["Action"]):
    """The actions :func:`run_watch` performed, with the session reads that failed beside them."""

    def __init__(self) -> None:
        super().__init__()
        self.failed_reads: list[FailedRead] = []


class WatchJira(Protocol):
    def read(self, key: str) -> IssueState: ...
    def add_label(self, key: str, label: str) -> None: ...
    def remove_label(self, key: str, label: str) -> None: ...
    def block(self, key: str) -> None: ...
    def comment(self, key: str, text: str, *, mention_lead: bool = False) -> None: ...


# The reader contract: ``None`` means the session does not exist (nothing to do); an
# exception — ``SessionUnreadableError`` or a ``requests`` error — means it could not be read.
SessionReader = Callable[[str], SessionData | None]
DefaultStoryReader = Callable[[str], str | None]
BudgetResolver = Callable[[InFlightStory, str | None], tuple[int | None, str]]


# --- story-file reads -------------------------------------------------------


def _frontmatter_text(content: str) -> str:
    m = _FRONTMATTER_RE.match(content)
    return m.group("body") if m else ""


def _frontmatter(content: str) -> dict[str, Any]:
    try:
        loaded = yaml.safe_load(_frontmatter_text(content))
    except yaml.YAMLError:
        return {}
    return loaded if isinstance(loaded, dict) else {}


def story_acu_budget(content: str | None) -> int | None:
    """The story file's ``acu_budget`` frontmatter, parsed as ``StoryMeta.acu_budget`` is."""
    return parse_acu_budget(_frontmatter(content).get("acu_budget")) if content else None


def recorded_override(content: str | None) -> int | None:
    """``acu_budget`` when the frontmatter line carries a reason comment, else None."""
    if not content:
        return None
    m = _OVERRIDE_RE.search(_frontmatter_text(content))
    return parse_acu_budget(int(m.group("n"))) if m else None


def _estimate_hours(content: str) -> float | None:
    raw = _frontmatter(content).get("estimate")
    return parse_estimate_hours(str(raw)) if raw is not None else None


# --- budget -----------------------------------------------------------------


def resolve_budget(
    story_budget: int | None,
    bindings_default: int | None,
    stories_root: Path,
    now: datetime,
) -> tuple[int | None, str]:
    """Story ``acu_budget`` → bindings ``ACU_BUDGET_DEFAULT`` → done-tier cohort → none."""
    if story_budget is not None:
        return story_budget, "story"
    if bindings_default is not None:
        return bindings_default, "bindings"
    cohort = default_acu_budget(load_story_records(stories_root), now)
    if cohort is not None:
        return cohort, "cohort"
    logger.info("no budget available — acting on wall-clock only")
    return None, "none"


# --- evaluation -------------------------------------------------------------


def _fmt(value: float) -> str:
    rounded = round(value, 1)
    return str(int(rounded)) if rounded == int(rounded) else f"{rounded:.1f}"


def last_recorded_acus(comments: Iterable[str]) -> float | None:
    """The highest ACU figure the watcher's own comments have recorded."""
    figures = [
        float(m.group("acus"))
        for text in comments
        for pattern in _RECORDED_ACUS_RES
        if (m := pattern.search(text))
    ]
    return max(figures) if figures else None


def _cap_reason(
    story: InFlightStory,
    state: IssueState,
    session: SessionData,
    budget: int | None,
    override: int | None,
    now: datetime,
) -> str | None:
    if budget is not None and session.acus >= budget:
        return f"{_fmt(session.acus)} ACUs against a budget of {budget}"
    if override is not None:
        return None  # a recorded override is the resumption; wall-clock does not re-cap it
    if state.status != STATUS_NAME_IN_PROGRESS:
        logger.info("%s: wall-clock check skipped — ticket is %s", story.key, state.status)
        return None
    if session.created_at is None:
        logger.info("%s: session created_at absent — wall-clock check skipped", story.key)
        return None
    estimate = _estimate_hours(story.content)
    if estimate is None:
        logger.info("%s: no parseable estimate — wall-clock check skipped", story.key)
        return None
    hours = (now - session.created_at).total_seconds() / 3600
    limit = WALL_CLOCK_OVERRUN * estimate
    if hours >= limit:
        return f"{_fmt(hours)} h against a 3× estimate of {_fmt(limit)} h"
    return None


def evaluate(
    story: InFlightStory,
    state: IssueState,
    session: SessionData,
    budget: int | None,
    *,
    default_content: str | None,
    now: datetime,
) -> list[Action]:
    """The Jira writes one story's reading calls for, given the ticket's current state."""
    key, acus = story.key, session.acus
    if state.labels & {SOFT_FLAG_LABEL, CAP_LABEL}:
        implied = last_recorded_acus(state.comments)
        if implied is not None and acus < implied:
            logger.info(
                "%s: stale session read — no action (%s < recorded %s)",
                key,
                _fmt(acus),
                _fmt(implied),
            )
            return []

    override = recorded_override(default_content)
    if CAP_LABEL in state.labels:
        if state.status == STATUS_NAME_BLOCKED:
            return []
        if override is not None and override > acus:
            return [
                Action("remove_label", key, label=CAP_LABEL),
                Action(
                    "comment",
                    key,
                    text=f"ACU watch: override recorded — budget {override}; continuing.",
                ),
            ]
        on_main = story_acu_budget(default_content)
        shown = "absent" if on_main is None else str(on_main)
        if on_main is not None and override is None:
            shown += " without a reason"
        return [
            Action("block", key),
            Action(
                "comment",
                key,
                text=(
                    "ACU watch: resumed without a recorded override — Blocked again "
                    f"(acu_budget on main: {shown}, consumed: {_fmt(acus)})"
                ),
                mention_lead=True,
            ),
        ]

    actions: list[Action] = []
    if (
        budget is not None
        and acus >= SOFT_FLAG_RATIO * budget
        and SOFT_FLAG_LABEL not in state.labels
    ):
        pct = round(acus / budget * 100)
        actions += [
            Action("add_label", key, label=SOFT_FLAG_LABEL),
            Action(
                "comment",
                key,
                text=(
                    f"ACU watch: {_fmt(acus)} of {budget} ACUs ({pct}%) — the session continues; "
                    "review whether it is grinding or thrashing (pickup spec § 8)."
                ),
            ),
        ]
    reason = _cap_reason(story, state, session, budget, override, now)
    if reason is not None:
        actions.append(Action("add_label", key, label=CAP_LABEL))
        if state.status != STATUS_NAME_BLOCKED:
            actions.append(Action("block", key))
        actions.append(
            Action(
                "comment",
                key,
                text=(
                    f"ACU watch: {reason} — Blocked. Resume per pickup spec § 7.1 after a merged "
                    "story-file edit records acu_budget: <n> with a reason; a ticket resumed "
                    "without one is Blocked again on the next run."
                ),
                mention_lead=True,
            )
        )
    return actions


def _apply(jira: WatchJira, action: Action) -> None:
    if action.kind == "add_label":
        jira.add_label(action.key, action.label)
    elif action.kind == "remove_label":
        jira.remove_label(action.key, action.label)
    elif action.kind == "block":
        jira.block(action.key)
    else:
        jira.comment(action.key, action.text, mention_lead=action.mention_lead)


def run_watch(
    stories: Iterable[InFlightStory],
    *,
    jira: WatchJira,
    read_session: SessionReader,
    read_default_story: DefaultStoryReader,
    budget_for: BudgetResolver,
    now: datetime,
    dry_run: bool = False,
) -> WatchResult:
    """Evaluate every in-flight story and perform (or, on dry-run, print) its actions.

    A failed session read is recorded in ``failed_reads`` and the loop moves on, so every
    readable story is still evaluated before the caller goes red.
    """
    performed = WatchResult()
    for story in stories:
        session_id = extract_session_id(story.content)
        if session_id is None:
            logger.info("%s: no agent_session_url at the PR head — skipped", story.key)
            continue
        try:
            session = read_session(session_id)
        except (SessionUnreadableError, requests.RequestException) as exc:
            logger.warning("%s: session %s read failed: %s", story.key, session_id, exc)
            performed.failed_reads.append(FailedRead(story.key, session_id, str(exc)))
            continue
        if session is None:
            logger.info("%s: session %s does not exist — skipped", story.key, session_id)
            continue
        default_content = read_default_story(story.story_path)
        budget, source = budget_for(story, default_content)
        acus = _fmt(session.acus)
        if budget is None:
            logger.info(
                "%s: %s ACUs, status=%s (no budget available)", story.key, acus, session.status
            )
        else:
            logger.info(
                "%s: %s of %s ACUs, status=%s (budget from %s)",
                story.key,
                acus,
                budget,
                session.status,
                source,
            )
        state = jira.read(story.key)
        for action in evaluate(
            story, state, session, budget, default_content=default_content, now=now
        ):
            if dry_run:
                print(f"[dry-run] {action.describe()}")
            else:
                _apply(jira, action)
            performed.append(action)
    return performed


# --- discovery --------------------------------------------------------------


def _decode_contents(payload: object) -> str | None:
    if not isinstance(payload, Mapping) or payload.get("encoding") != "base64":
        return None
    try:
        return base64.b64decode(str(payload.get("content", ""))).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError):
        return None


def _story_paths_by_key(stories_root: Path, repo_root: Path) -> dict[str, str]:
    paths: dict[str, str] = {}
    for path in sorted(stories_root.rglob("*.md")):
        try:
            key = _frontmatter(path.read_text(encoding="utf-8")).get("jira_key")
        except OSError:
            continue
        if isinstance(key, str) and key:
            try:
                paths.setdefault(key, path.resolve().relative_to(repo_root.resolve()).as_posix())
            except ValueError:
                paths.setdefault(key, path.as_posix())
    return paths


def _pr_number(raw: object) -> int:
    return raw if isinstance(raw, int) and not isinstance(raw, bool) else 0


def discover_in_flight(
    fetch: JsonFetcher,
    repo: str,
    project_key: str,
    stories_root: Path,
    *,
    repo_root: Path | None = None,
) -> list[InFlightStory]:
    """Open PRs on ``<project_key>-<n>/<slug>`` branches carrying the key in their title."""
    pulls = fetch(f"repos/{repo}/pulls?state=open")
    if not isinstance(pulls, list):
        raise WatchInputUnreadable(f"could not list open pull requests for {repo}")
    story_paths = _story_paths_by_key(stories_root, repo_root or Path.cwd())
    found: list[InFlightStory] = []
    for pull in pulls:
        if not isinstance(pull, Mapping):
            continue
        head = pull.get("head") if isinstance(pull.get("head"), Mapping) else {}
        branch, sha = str(head.get("ref", "")), str(head.get("sha", ""))  # type: ignore[union-attr]
        m = _BRANCH_RE.match(branch)
        if m is None or not m.group("key").startswith(f"{project_key}-"):
            continue
        key = m.group("key")
        if not re.search(rf"\b{re.escape(key)}\b", str(pull.get("title", ""))):
            continue
        story_path = story_paths.get(key)
        if story_path is None:
            logger.info(
                "%s: no story file with this jira_key under %s — skipped", key, stories_root
            )
            continue
        content = _decode_contents(fetch(f"repos/{repo}/contents/{story_path}?ref={sha}"))
        if content is None:
            logger.info("%s: story file unreadable at %s — skipped", key, sha)
            continue
        found.append(
            InFlightStory(key, _pr_number(pull.get("number")), branch, sha, story_path, content)
        )
    return found


# --- live Devin session read ------------------------------------------------

_ACU_FIELDS = ("acus_consumed", "total_acus", "acus")


def read_devin_session(
    session_id: str,
    api_token: str,
    org_id: str,
    api_root: str = DEFAULT_DEVIN_API_ROOT,
) -> SessionData | None:
    """One session's ACUs under the explicit reader contract.

    HTTP 404 → ``None`` (no such session); 401 → :class:`DevinAuthError` (the run aborts);
    403 → ``SessionUnreadableError``; any other failure — a non-2xx status, a transport error,
    an unparseable or ACU-less payload — → :class:`SessionReadFailed`.
    """
    devin_id = session_id if session_id.startswith("devin-") else f"devin-{session_id}"
    root = api_root.strip().rstrip("/") or DEFAULT_DEVIN_API_ROOT
    url = f"{root}/v3/organizations/{org_id}/sessions/{devin_id}"
    try:
        resp = requests.get(url, headers={"Authorization": f"Bearer {api_token}"}, timeout=30)
    except requests.RequestException as exc:
        raise SessionReadFailed(session_id, str(exc), url) from exc
    if resp.status_code == 404:
        return None
    if resp.status_code == 401:
        raise DevinAuthError(resp.status_code, url)
    if resp.status_code == 403:
        raise SessionUnreadableError(session_id, resp.status_code, url)
    if not resp.ok:
        raise SessionReadFailed(session_id, f"HTTP {resp.status_code}", url, resp.status_code)
    try:
        data = resp.json()
    except ValueError as exc:
        raise SessionReadFailed(session_id, "unparseable response body", url, 200) from exc
    raw = next(
        (data[f] for f in _ACU_FIELDS if isinstance(data, dict) and data.get(f) is not None), None
    )
    if raw is None:
        raise SessionReadFailed(session_id, "no ACU field in the response", url, 200)
    status = data.get("status")
    return SessionData(
        acus=float(raw),
        status=None if status is None else str(status),
        created_at=parse_created_at(data.get("created_at")),
    )


# --- live Jira --------------------------------------------------------------


class JiraWatchClient:
    """:class:`WatchJira` over the framework's :class:`JiraClient`."""

    def __init__(self, client: JiraClient, lead_account_id: str | None) -> None:
        self.client = client
        self.lead_account_id = lead_account_id

    def read(self, key: str) -> IssueState:
        fields = self.client.get_issue(key).get("fields", {})
        return IssueState(
            labels=set(fields.get("labels") or []),
            status=str((fields.get("status") or {}).get("name", "")),
            comments=_issue_comment_bodies(self.client, key),
        )

    def add_label(self, key: str, label: str) -> None:
        self.client.add_label(key, label)

    def remove_label(self, key: str, label: str) -> None:
        self.client.remove_label(key, label)

    def block(self, key: str) -> None:
        for transition in self.client.get_transitions(key):
            target = (transition.get("to") or {}).get("name") or transition.get("name")
            if target == STATUS_NAME_BLOCKED:
                self.client.transition_issue(key, str(transition["id"]))
                return
        logger.warning("%s: no transition to %s available", key, STATUS_NAME_BLOCKED)

    def comment(self, key: str, text: str, *, mention_lead: bool = False) -> None:
        if mention_lead and self.lead_account_id:
            self.client.add_mention_comment(key, self.lead_account_id, text)
        else:
            self.client.add_comment(key, text)


class _UnreadableJira:
    """Dry-run stand-in when Jira credentials are absent: reads as unlabeled and In Progress
    (so a dry-run still shows every cap the readings call for), writes nothing."""

    def read(self, key: str) -> IssueState:
        return IssueState(labels=set(), status=STATUS_NAME_IN_PROGRESS)

    def add_label(self, key: str, label: str) -> None:
        raise AssertionError("dry-run never writes")

    remove_label = add_label

    def block(self, key: str) -> None:
        raise AssertionError("dry-run never writes")

    def comment(self, key: str, text: str, *, mention_lead: bool = False) -> None:
        raise AssertionError("dry-run never writes")


# --- CLI --------------------------------------------------------------------


def _project_key(bindings_path: Path) -> str | None:
    try:
        loaded = yaml.safe_load(bindings_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    bindings = loaded.get("playbook_bindings") if isinstance(loaded, dict) else None
    key = bindings.get("PROJECT_KEY") if isinstance(bindings, dict) else None
    return str(key) if key else None


def _build_jira(environ: Mapping[str, str], project_key: str, dry_run: bool) -> WatchJira:
    try:
        auth = resolve_jira_auth_config(environ, dry_run=dry_run)
    except (ValueError, requests.RequestException) as exc:
        if dry_run:
            logger.warning(
                "Jira auth unavailable (%s) — dry-run reads every ticket as unlabeled", exc
            )
            return _UnreadableJira()
        raise
    client = JiraClient(
        base_url=auth.base_url,
        project_key=project_key,
        oauth_access_token=auth.oauth_access_token,
    )
    lead = discover_project_lead_account_id(client.session, client.base_url, project_key)
    return JiraWatchClient(client, lead)


def main(argv: list[str] | None = None, environ: Mapping[str, str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True, help="owner/name of the repository")
    parser.add_argument("--stories-root", required=True, type=Path, help="story tree root")
    parser.add_argument("--dry-run", action="store_true", help="print actions; perform none")
    parser.add_argument("--now", help="ISO-8601 instant to evaluate at (default: now)")
    parser.add_argument("--bindings", type=Path, default=Path(DEFAULT_BINDINGS_PATH))
    parser.add_argument("--project-key", help="default: PROJECT_KEY from the bindings")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    env = os.environ if environ is None else environ

    now = parse_created_at(args.now) if args.now else datetime.now(UTC)
    if now is None:
        parser.error(f"--now is not an ISO-8601 instant: {args.now}")
    project_key = args.project_key or _project_key(args.bindings)
    if not project_key:
        parser.error(f"no --project-key and no PROJECT_KEY in {args.bindings}")
    missing = [
        n for n in ("GITHUB_TOKEN", "DEVIN_ENTERPRISE_ACU_TOKEN", "DEVIN_ORG_ID") if not env.get(n)
    ]
    if missing:
        print(f"::error::acu_watch needs {', '.join(missing)}", file=sys.stderr)
        return 1

    fetch = build_github_fetcher(env["GITHUB_TOKEN"])
    repo_meta = fetch(f"repos/{args.repo}")
    default_branch = (
        str(repo_meta.get("default_branch")) if isinstance(repo_meta, Mapping) else ""
    ) or "main"
    bindings_default = read_acu_bindings(args.bindings).budget_default
    devin_token, org_id = env["DEVIN_ENTERPRISE_ACU_TOKEN"], env["DEVIN_ORG_ID"]
    api_root = env.get("DEVIN_SESSION_API_ROOT") or DEFAULT_DEVIN_API_ROOT

    def read_default_story(path: str) -> str | None:
        return _decode_contents(fetch(f"repos/{args.repo}/contents/{path}?ref={default_branch}"))

    def budget_for(story: InFlightStory, default_content: str | None) -> tuple[int | None, str]:
        story_budget = story_acu_budget(default_content) or story_acu_budget(story.content)
        return resolve_budget(story_budget, bindings_default, args.stories_root, now)

    try:
        stories = discover_in_flight(fetch, args.repo, project_key, args.stories_root)
    except WatchInputUnreadable as exc:
        print(f"::error::{exc.reason}", file=sys.stderr)
        return 1
    logger.info("%d in-flight %s stories", len(stories), project_key)
    try:
        result = run_watch(
            stories,
            jira=_build_jira(env, project_key, args.dry_run),
            read_session=lambda sid: read_devin_session(sid, devin_token, org_id, api_root),
            read_default_story=read_default_story,
            budget_for=budget_for,
            now=now,
            dry_run=args.dry_run,
        )
    except DevinAuthError as exc:
        print(
            f"::error::DEVIN_ENTERPRISE_ACU_TOKEN rejected ({exc.status_code}) at {exc.url}",
            file=sys.stderr,
        )
        return 1
    if result.failed_reads:
        failed = " ".join(f"{r.key}={r.session_id}" for r in result.failed_reads)
        print(
            f"::error::{len(result.failed_reads)} session read(s) failed: {failed}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
