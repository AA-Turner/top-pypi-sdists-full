"""The per-goal Bayesian feed at the end of a stored run (moved from the route).

When a run's context names a goal (``goal:<slug>``) and a step produced a
structured ``dispatch-outcome`` block (the ``goal-pursue`` skill), the outcome
is recorded as a pursuit attempt on the goal and fed into the goal's trust
posterior — the same semantics as the heartbeat-driven pursuit, so both
accumulate evidence on one posterior. Until WFL1-02 this ran inside
``POST /api/orchestrator/workflow/{id}``; it now runs when a run ends,
unchanged, and its outcome is an event on the run.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Awaitable, Callable, Sequence
from typing import Any

log = logging.getLogger(__name__)

# arch:deterministic — the reference syntax a skill writes into a run's
# context; the slug format matches CoachService.create_goal.
_GOAL_IN_CONTEXT_RE = re.compile(r"\bgoal\s*[:=]\s*([a-z0-9][a-z0-9-]{0,80})\b", re.IGNORECASE)

# arch:deterministic — the dispatch-outcome vocabulary of goal-pursue mapped
# onto the trust service's three ratings.
_RATING = {"keep": "good", "discard": "needs_improvement", "crash": "redo"}  # arch:deterministic — goal-pursue's outcome words onto the trust service's three ratings


def extract_goal_slug(context: str) -> str:
    """The goal slug referenced in a run's context, or ""."""
    if not context:
        return ""
    m = _GOAL_IN_CONTEXT_RE.search(context)
    return m.group(1).lower() if m else ""


def latest_dispatch_outcome(contents: Sequence[str]) -> dict[str, Any]:
    """The newest parseable ``dispatch-outcome`` block among step results.

    Empty when none: a run that produced no structured outcome does not move
    the posterior.
    """
    from agntspace.coach.dispatch_outcome import parse_dispatch_outcome

    for content in reversed(list(contents)):
        parsed = parse_dispatch_outcome(content or "")
        if parsed:
            return parsed
    return {}


async def feed_goal(context: str, contents: Sequence[str], *, coach: Any, trust_service: Any) -> dict[str, Any]:
    """Record the outcome on the goal and feed its trust. Never raises."""
    from agntspace.activity.decisions import mark_actions_authorized
    from agntspace.infra.sync_offload import run_sync_service

    goal_slug = extract_goal_slug(context)
    if not goal_slug:
        return {"attempted": False}
    parsed = latest_dispatch_outcome(contents)
    if not parsed.get("outcome"):
        return {"attempted": False}
    outcome = parsed["outcome"]
    feed: dict[str, Any] = {
        "attempted": True, "goal_slug": goal_slug, "outcome": outcome,
        "pursuit_recorded": False, "trust_signal_sent": False,
    }
    if coach is not None:
        # record_pursuit_attempt writes goals/<slug>.md with
        # contract_action="create_task": internal bookkeeping on a resource
        # the person already owns, authorized in this run's scope only.
        mark_actions_authorized(["create_task"])
        try:
            await run_sync_service(
                coach.record_pursuit_attempt, goal_slug,
                succeeded=(outcome == "keep"), cost=0.0, outcome=outcome,
                hypothesis=parsed.get("hypothesis", ""), action=parsed.get("action", ""),
                observation=parsed.get("observation", ""), metric_delta=parsed.get("metric_delta", ""),
                reason=parsed.get("reason", ""),
            )
            feed["pursuit_recorded"] = True
        except FileNotFoundError:
            feed["pursuit_recorded"] = False  # the goal named in the context does not exist
        except Exception as exc:  # noqa: BLE001 — the feed is fail-open; the run already ended
            feed["pursuit_error"] = str(exc)[:200]
    rating = _RATING.get(outcome)
    if trust_service is not None and coach is not None and feed["pursuit_recorded"] and rating:
        try:
            status = coach.get_pursuit_status(goal_slug)
            domain = status.get("domain") or "general"
            await run_sync_service(trust_service.record_feedback, domain, rating, goal_key=goal_slug)
            feed.update({"trust_signal_sent": True, "trust_domain": domain, "trust_rating": rating})
        except Exception as exc:  # noqa: BLE001
            feed["trust_error"] = str(exc)[:200]
    return feed


def make_goal_feed(*, coach: Any, trust_service: Any) -> Callable[[dict[str, Any], list[Any]], Awaitable[dict]]:
    """The engine's end-of-run hook, inside the run's own correlation scope."""

    async def on_end(run: dict[str, Any], results: list[Any]) -> dict[str, Any]:
        from agntspace.activity.decisions import correlation_scope

        with correlation_scope(run["correlation_id"]):
            return await feed_goal(
                str(run.get("context") or ""), [r.content for r in results],
                coach=coach, trust_service=trust_service,
            )

    return on_end
