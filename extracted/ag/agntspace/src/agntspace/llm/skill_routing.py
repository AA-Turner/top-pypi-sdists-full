"""Typed tier recommendation at the skill dispatch boundary.

Strategy and disclosure live in typed-decisions/config/policy.yaml. The
shipped site is shadow-only; primary is an explicit later policy change.
"""

from __future__ import annotations

from collections.abc import Callable

from agntspace.llm.decision_router import DecisionRouter
from agntspace.llm.model_router import current_routing_decision, routing_decision_scope

_TYPED_MODEL_ROUTE_SITE = "model_route"


async def route_skill_model(
    router: DecisionRouter | None,
    *,
    task: str,
    skill: str,
    agent: str,
    model: str | None,
    tier: str,
    resolve: Callable[[str], str | None],
    model_override: str | None = None,
    prefer_local: bool = False,
) -> str | None:
    """Return the existing model in shadow, on refusal, or on failure.

    Only a confident primary recommendation can change the default tier.
    Explicit choices (including model-bound effort) and assignments win.
    The resolver retains the normal profile and local-routing rules.
    No task text is included in durable comparison metadata.
    """
    if router is None or not skill or not model:
        return model
    policy = router.site(_TYPED_MODEL_ROUTE_SITE)
    baseline = current_routing_decision()
    # An old context from a different resolution must not be attributed here.
    baseline = baseline if baseline and baseline.model_name == model else None
    actual = {
        "tier": baseline.tier_resolved if baseline else "",
        "requested_tier": tier,
        "model": model,
        "assignment_layer": baseline.assignment_layer if baseline else "",
    }
    protected = bool(model_override or actual["assignment_layer"])
    context = {
        "skill": skill, "agent": agent, "baseline": actual,
        "model_choice_preserved": protected, "prefer_local": prefer_local,
    }
    # Classifier costs must not inherit the skill model's routing attribution.
    with routing_decision_scope():
        outcome = await router.decide(
            _TYPED_MODEL_ROUTE_SITE,
            {"task_excerpt": policy.excerpt(task)},
            context=context,
        )
    if outcome is None:
        return model
    chosen = outcome.choice("tier")
    if not outcome.applies:
        await router.record_shadow_comparison(
            outcome, actual,
            agreed=(chosen == actual["tier"]) if actual["tier"] else None,
        )
        return model
    if protected or chosen not in {"fast", "capable", "reasoning"}:
        return model
    probability = outcome.choice_probability("tier")
    if probability is None or not probability >= policy.threshold("min_probability", 0.8):
        return model
    return resolve(chosen) or model
