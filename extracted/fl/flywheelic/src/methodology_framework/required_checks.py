"""The required status-check contexts of a repository's default branch, from its rulesets.

Shared by the populator's ``first_pass_ci`` derivation and the writeback merge
(``writeback_merge``): both must judge a PR against the checks the rulesets
actually require, never a guessed default.
"""

from __future__ import annotations

import logging
import weakref
from typing import Callable

from methodology_framework.story_model import JsonValue

logger = logging.getLogger(__name__)

# ``GET`` paths of the GitHub REST API, injected as a fetcher (path -> parsed JSON
# or None) so readers are testable against recorded responses.
JsonFetcher = Callable[[str], JsonValue | None]


def _as_list(value: JsonValue | None) -> list[JsonValue]:
    return value if isinstance(value, list) else []


def _as_dict(value: JsonValue | None) -> dict[str, JsonValue]:
    return value if isinstance(value, dict) else {}


def _as_str(value: JsonValue | None) -> str | None:
    return value if isinstance(value, str) and value else None


def _as_int(value: JsonValue | None) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


# Per-fetcher cache: the rulesets are read once per run, not per story or PR.
_REQUIRED_CHECKS_CACHE: weakref.WeakKeyDictionary[
    JsonFetcher, dict[str, frozenset[str] | None]
] = weakref.WeakKeyDictionary()


def _ruleset_covers_default_branch(
    detail: dict[str, JsonValue], default_branch: Callable[[], str | None]
) -> bool:
    """Whether the ruleset's ``ref_name`` conditions include the default branch.

    *default_branch* is read lazily, only for a ruleset naming a literal branch.
    """
    ref_name = _as_dict(_as_dict(detail.get("conditions")).get("ref_name"))
    include = {_as_str(entry) for entry in _as_list(ref_name.get("include"))}
    exclude = {_as_str(entry) for entry in _as_list(ref_name.get("exclude"))}
    if "~DEFAULT_BRANCH" in exclude:
        return False
    if "~DEFAULT_BRANCH" in include:
        return True
    # Only a literal branch name can be "the branch name"; a glob such as
    # ``refs/heads/fb/**`` is not read as covering the default branch.
    literals = {name for name in include if name and not any(ch in name for ch in "*?[")}
    if not literals:
        return False
    branch = default_branch()
    if not branch:
        return False
    names = {branch, f"refs/heads/{branch}"}
    return bool(literals & names) and not exclude & names


def _read_required_check_names(repo_slug: str, fetch: JsonFetcher) -> frozenset[str] | None:
    listing = fetch(f"repos/{repo_slug}/rulesets")
    if not isinstance(listing, list):
        logger.info(
            "first_pass_ci: rulesets for %s are unreadable (403 without administration: read, "
            "or network) — no required set from rulesets",
            repo_slug,
        )
        return None

    def default_branch() -> str | None:
        return _as_str(_as_dict(fetch(f"repos/{repo_slug}")).get("default_branch"))

    contexts: set[str] = set()
    for raw in listing:
        entry = _as_dict(raw)
        ruleset_id = _as_int(entry.get("id"))
        if (
            ruleset_id is None
            or _as_str(entry.get("enforcement")) != "active"
            or _as_str(entry.get("target")) != "branch"
        ):
            continue
        detail = _as_dict(fetch(f"repos/{repo_slug}/rulesets/{ruleset_id}"))
        if _as_str(detail.get("enforcement")) != "active":
            continue
        if not _ruleset_covers_default_branch(detail, default_branch):
            continue
        for rule in _as_list(detail.get("rules")):
            rule_doc = _as_dict(rule)
            if _as_str(rule_doc.get("type")) != "required_status_checks":
                continue
            checks = _as_dict(rule_doc.get("parameters")).get("required_status_checks")
            for check in _as_list(checks):
                context = _as_str(_as_dict(check).get("context"))
                if context:
                    contexts.add(context)
    if not contexts:
        logger.info(
            "first_pass_ci: no active ruleset on %s's default branch lists a required "
            "status check — no required set from rulesets",
            repo_slug,
        )
        return None
    return frozenset(contexts)


def required_check_names(repo_slug: str, fetch: JsonFetcher) -> frozenset[str] | None:
    """The required status-check contexts of *repo_slug*'s default branch, from its rulesets.

    Reads ``GET repos/{slug}/rulesets`` and, for each ruleset whose ``enforcement``
    is ``active`` (``evaluate`` and ``disabled`` stage checks, they do not require
    them) and whose ``target`` is ``branch``, ``GET repos/{slug}/rulesets/{id}``;
    a ruleset whose conditions include the default branch (``~DEFAULT_BRANCH`` or
    the branch name) contributes every ``parameters.required_status_checks[].context``
    of its ``required_status_checks`` rules. Returns the union, or None (one log
    line) when the endpoint is unreadable or no ruleset lists a required check.
    Cached per fetcher, so a run reads the rulesets once.
    """
    per_fetcher = _REQUIRED_CHECKS_CACHE.setdefault(fetch, {})
    if repo_slug not in per_fetcher:
        per_fetcher[repo_slug] = _read_required_check_names(repo_slug, fetch)
    return per_fetcher[repo_slug]
