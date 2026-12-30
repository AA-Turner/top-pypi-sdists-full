"""Close the Jira ticket a merged router PR delivers — by head branch, never by title.

The single closer for Flywheel-managed projects (decision record:
``methodology/followups.md`` § "One closer, skeleton-owned"). A ``pull_request``
``closed`` event closes a ticket only when every one of these holds:

- the PR merged into the repository's default branch;
- its author's login fullmatches an ``AGENT_COMMIT_IDENTITIES`` regex from the
  bindings file (absent key = empty list = nothing ever closes);
- its head ref is a router branch: ``<PROJECT_KEY>-<n>/<slug>`` closes that story,
  ``fb/<epic-slug>`` closes the Epic keyed by the ``<KEY>.md`` marker in
  ``<stories-dir>/<epic-slug>/``;
- the story ticket is ``In Review``, ``In Progress``, or ``Blocked`` (an Epic:
  any non-terminal status).

A story already ``Done`` is a no-op; any other story status fails with the key
and status. Epics skip both ``Done`` and ``Won't do``.

The PR title and body are never read to decide what closes, so a key anywhere
else closes nothing. The title is read once, after the decision is "nothing", to
fail a story PR merged from a non-router branch.

Usage::

    python -m methodology_framework.jira_close_on_merge \\
        --event "$GITHUB_EVENT_PATH" --bindings .flywheel/playbook-bindings.yml \\
        --stories-dir docs/stories
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Protocol

import requests
import yaml

from methodology_framework.jira_discovery import (
    STATUS_NAME_BLOCKED,
    STATUS_NAME_DONE,
    STATUS_NAME_IN_PROGRESS,
    STATUS_NAME_IN_REVIEW,
    STATUS_NAME_WONT_DO,
)
from methodology_framework.story_discovery import KEYED_EPIC_MARKER_RE

logger = logging.getLogger(__name__)

AGENT_IDENTITIES_KEY = "AGENT_COMMIT_IDENTITIES"
PROJECT_KEY_BINDING = "PROJECT_KEY"
STORY_CLOSABLE_STATUSES = frozenset(
    {STATUS_NAME_IN_REVIEW, STATUS_NAME_IN_PROGRESS, STATUS_NAME_BLOCKED}
)
EPIC_TERMINAL_STATUSES = frozenset({STATUS_NAME_DONE, STATUS_NAME_WONT_DO})

_FB_HEAD_RE = re.compile(r"^fb/(?P<slug>[^/]+)$")


@dataclass(frozen=True)
class CloseDecision:
    """What a merged PR closes: a story, an Epic, or nothing (with the reason)."""

    key: str | None
    kind: Literal["story", "epic", "none"]
    reason: str


class TransitionClient(Protocol):
    """The slice of ``JiraClient`` the closer uses."""

    def get_issue_status_name(self, key: str) -> str: ...

    def get_transitions(self, key: str) -> list[dict[str, Any]]: ...

    def transition_issue(self, key: str, transition_id: str) -> None: ...


def _none(reason: str) -> CloseDecision:
    return CloseDecision(key=None, kind="none", reason=reason)


def project_key_from_bindings(bindings: Mapping[str, Any]) -> str | None:
    """``PROJECT_KEY`` from ``playbook_bindings:`` (or the top level), else None."""
    nested = bindings.get("playbook_bindings")
    for source in (nested if isinstance(nested, Mapping) else {}, bindings):
        value = source.get(PROJECT_KEY_BINDING)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def agent_identities_from_bindings(bindings: Mapping[str, Any]) -> list[str]:
    """The ``AGENT_COMMIT_IDENTITIES`` regexes; an absent or malformed key is empty."""
    value = bindings.get(AGENT_IDENTITIES_KEY)
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str) and item]


def decide(
    pr: dict[str, Any],
    bindings: Mapping[str, Any],
    epic_key_for_slug: Callable[[str], str | None],
) -> CloseDecision:
    """Decide which ticket, if any, the ``pull_request`` payload *pr* closes."""
    if pr.get("merged") is not True:
        return _none("pr_not_merged")

    base = pr.get("base") or {}
    default_branch = (base.get("repo") or {}).get("default_branch")
    if not default_branch or base.get("ref") != default_branch:
        return _none("base_not_default_branch")

    login = (pr.get("user") or {}).get("login") or ""
    if not any(
        re.fullmatch(pattern, login) for pattern in agent_identities_from_bindings(bindings)
    ):
        return _none("author_not_an_agent")

    head_ref = (pr.get("head") or {}).get("ref") or ""
    project_key = project_key_from_bindings(bindings)
    if project_key:
        story = re.match(rf"^(?P<key>{re.escape(project_key)}-[0-9]+)/", head_ref)
        if story:
            return CloseDecision(key=story.group("key"), kind="story", reason="story_branch")

    epic = _FB_HEAD_RE.match(head_ref)
    if epic:
        key = epic_key_for_slug(epic.group("slug"))
        if key is None:
            return _none("epic_marker_not_synced")
        return CloseDecision(key=key, kind="epic", reason="feature_branch")

    return _none("head_not_a_router_branch")


def misbranched_story_key(pr: Mapping[str, Any], bindings: Mapping[str, Any]) -> str | None:
    """The first whole-word ``<PROJECT_KEY>-<n>`` in *pr*'s title, else None.

    Read only after ``decide`` returned ``head_not_a_router_branch``: a keyed agent
    PR merged from any other head is a story the closer could not close.
    """
    project_key = project_key_from_bindings(bindings)
    if not project_key:
        return None
    title = pr.get("title")
    if not isinstance(title, str):
        return None
    match = re.search(rf"\b{re.escape(project_key)}-[0-9]+\b", title)
    return match.group(0) if match else None


def epic_key_lookup(stories_dir: Path) -> Callable[[str], str | None]:
    """A slug → Epic key reader over the ``<KEY>.md`` markers under *stories_dir*."""

    def lookup(slug: str) -> str | None:
        epic_dir = stories_dir / slug
        if not epic_dir.is_dir():
            return None
        stems = sorted(
            path.stem
            for path in epic_dir.iterdir()
            if path.is_file() and KEYED_EPIC_MARKER_RE.match(path.name)
        )
        if len(stems) != 1:
            if stems:
                logger.warning("%s holds more than one keyed marker: %s", epic_dir, stems)
            return None
        return stems[0]

    return lookup


def _jira_call[T](key: str, call: str, fn: Callable[[], T]) -> T:
    """Run one Jira call; a failed read or write is could-not-tell, named by key and call."""
    try:
        return fn()
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else exc
        raise RuntimeError(f"{key}: {call} failed: HTTP {status}") from exc
    except requests.RequestException as exc:
        raise RuntimeError(f"{key}: {call} failed: {exc}") from exc


def close(client: TransitionClient, decision: CloseDecision, head_ref: str) -> int:
    """Apply the status guard and the Done transition for a story or epic decision."""
    assert decision.key is not None
    key = decision.key
    status = _jira_call(key, "get_issue_status_name", lambda: client.get_issue_status_name(key))
    if decision.kind == "story":
        if status != STATUS_NAME_DONE and status not in STORY_CLOSABLE_STATUSES:
            raise RuntimeError(f"{key} cannot close from {status}")
        skip = status == STATUS_NAME_DONE
    else:
        skip = status in EPIC_TERMINAL_STATUSES
    if skip:
        print(f"skipped: {key} is {status}")
        return 0

    transitions = _jira_call(key, "get_transitions", lambda: client.get_transitions(key))
    done = [t for t in transitions if (t.get("to") or {}).get("name") == STATUS_NAME_DONE]
    if not done:
        available = ", ".join(
            f"{t.get('name')} → {(t.get('to') or {}).get('name')}" for t in transitions
        )
        raise RuntimeError(
            f"{key} has no transition to {STATUS_NAME_DONE} from {status}; "
            f"available: {available or 'none'}"
        )
    transition_id = str(done[0]["id"])
    _jira_call(key, "transition_issue", lambda: client.transition_issue(key, transition_id))
    print(f"transitioned {key} {status} → {STATUS_NAME_DONE} (head {head_ref})")
    return 0


def _load_bindings(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    return loaded if isinstance(loaded, dict) else {}


def _build_client(project_key: str) -> TransitionClient:
    from methodology_framework.jira_auth import resolve_jira_auth_config
    from methodology_framework.jira_client import JiraClient

    auth = resolve_jira_auth_config(os.environ, dry_run=False)
    return JiraClient(
        base_url=auth.base_url,
        project_key=project_key,
        oauth_access_token=auth.oauth_access_token,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Transition the ticket a merged router PR delivers to Done."
    )
    parser.add_argument("--event", required=True, type=Path, help="pull_request event JSON")
    parser.add_argument("--bindings", required=True, type=Path, help="playbook bindings YAML")
    parser.add_argument("--stories-dir", default=Path("docs/stories"), type=Path)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    event = json.loads(args.event.read_text(encoding="utf-8"))
    pr = event.get("pull_request") if isinstance(event, dict) else None
    if not isinstance(pr, dict):
        print("no-op: event carries no pull_request")
        return 0

    bindings = _load_bindings(args.bindings)
    if not agent_identities_from_bindings(bindings):
        print(
            f"::warning::{AGENT_IDENTITIES_KEY} is unset or empty in {args.bindings} — "
            "no PR can close a ticket until it names the agent identities"
        )
    if project_key_from_bindings(bindings) is None:
        fallback = os.environ.get("FLYWHEEL_PROJECT_KEY", "").strip()
        if fallback:
            bindings = {**bindings, PROJECT_KEY_BINDING: fallback}

    head_ref = (pr.get("head") or {}).get("ref") or ""
    decision = decide(pr, bindings, epic_key_lookup(args.stories_dir))
    if decision.kind == "none":
        if decision.reason == "head_not_a_router_branch":
            key = misbranched_story_key(pr, bindings)
            if key is not None:
                project_key = project_key_from_bindings(bindings)
                number = pr.get("number", "?")
                print(
                    f"::error::{key}: merged agent PR #{number} has head '{head_ref}', "
                    f"not a router branch ({project_key}-<n>/<slug>) — {key} was not "
                    "closed; close it by hand"
                )
                return 1
        print(f"no-op: {decision.reason} (head {head_ref or '<none>'})")
        return 0

    project_key = project_key_from_bindings(bindings) or ""
    try:
        return close(_build_client(project_key), decision, head_ref)
    except RuntimeError as exc:
        print(f"::error::{exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
