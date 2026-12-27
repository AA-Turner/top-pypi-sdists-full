"""Explicit, bounded Jev target recommendation and failover policy."""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Any, Protocol

from agntspace.agent_execution.recovery import recovery_for_reason
from agntspace.infra.cost_tracker import get_pricing
from agntspace.llm.decision_router import DecisionRouter
from agntspace.llm.selection_policy import (
    BudgetScope,
    ModelSelectionService,
    SelectionConstraints,
    SelectionReceipt,
    SelectionRefused,
    SelectionSelectors,
    binding_selector,
    eligible_targets,
)

_TYPED_TASK_MODEL_SITE = "task_model_route"
MODEL_CHOICE_CONFIG_SECTION = "model_choice"
JEV_SCOPES = frozenset({"task", "conversation"})
MAX_FAILOVER_ATTEMPTS = 3
MAX_FAILOVER_COOLDOWN_SECONDS = 86_400


@dataclass(frozen=True)
class JevRecommendation:
    target_id: str
    confidence: float | None = None
    call_id: str = ""
    reason_code: str = ""


class JevTargetRecommender(Protocol):
    async def recommend(
        self,
        *,
        candidates: Sequence[Mapping[str, Any]],
        state: Mapping[str, Any],
        scope: str,
    ) -> JevRecommendation | None: ...


def _price(target: Mapping[str, Any]) -> float | None:
    """Input plus output price per 1M tokens; None when the price list has no
    entry for this exact model (the list's default is not this model's price)."""
    table = get_pricing()
    model = str(target.get("model") or "")
    entry = table.get(model) or table.get(model.split("/", 1)[-1])
    if not isinstance(entry, Mapping):
        return None
    try:
        return float(entry["input"]) + float(entry["output"])
    except (KeyError, TypeError, ValueError):
        return None


def describe_candidates(candidates: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    """``{target id: facts}`` for the choice's options.

    An option that is only an id gives a judge nothing to compare. Prices are
    ordered here and offered as a rank, because comparing numbers is code's
    job and the decision model is documented as weak at it.
    """
    places = {"this_machine": "this computer", "remote_node": "a paired computer", "cloud": "a cloud service"}
    paid = sorted({p for t in candidates if t.get("billing") == "api" and (p := _price(t)) is not None})
    out: dict[str, str] = {}
    for target in candidates:
        billing = str(target.get("billing") or "unknown")
        price = _price(target) if billing == "api" else None
        if billing == "free":
            cost = "free to use"
        elif billing == "subscription":
            cost = "included in a subscription, no charge per task"
        elif price is None:
            cost = "price unknown"
        elif len(paid) == 1:
            cost = "paid per use"
        else:
            cost = f"paid per use, price rank {paid.index(price) + 1} of {len(paid)} (1 is cheapest)"
        facts = [
            f"Model {target.get('model') or target.get('id')}",
            f"runs on {places.get(str(target.get('location') or ''), 'an unknown location')}",
            cost,
        ]
        caps = target.get("capabilities")
        caps = caps if isinstance(caps, Mapping) else {}
        tools = str(caps.get("tool_calling") or "unknown")
        if tools != "unknown":
            facts.append(f"tool use: {tools}")
        if caps.get("vision") is True:
            facts.append("reads images")
        window = caps.get("ctx_window")
        if isinstance(window, int) and window > 0:
            facts.append(f"reads up to {window:,} tokens at once")
        out[str(target.get("id") or "")] = "; ".join(facts)
    return out


class DecisionRouterJevRecommender:
    """Use the governed typed-decision router for optional model advice.

    The adapter deliberately owns no provider credentials or disclosure
    policy.  The declared router site decides whether the call is allowed,
    truncates the task excerpt, records the answer and accounts for its cost.
    """

    SITE = _TYPED_TASK_MODEL_SITE
    QUESTION = "target"

    def __init__(self, router: DecisionRouter) -> None:
        self._router = router

    async def recommend(
        self,
        *,
        candidates: Sequence[Mapping[str, Any]],
        state: Mapping[str, Any],
        scope: str,
    ) -> JevRecommendation | None:
        if not candidates:
            return None
        site = self._router.site(self.SITE)
        # Only the task's own words leave, cut to the site's disclosure
        # ceiling. Project ids, sharing switches and anything else a caller
        # keeps in ``state`` say nothing about which model fits, so they stay.
        excerpt = site.excerpt(str(state.get("task") or "").strip())
        if not excerpt:
            return None
        call_id = uuid.uuid4().hex
        outcome = await self._router.decide(
            self.SITE,
            {"task_excerpt": excerpt},
            runtime_criteria={self.QUESTION: describe_candidates(candidates)},
            context={"call_id": call_id, "scope": str(scope or "task")[:80]},
        )
        # Shadow and off sites may observe but never steer execution.
        if outcome is None or not outcome.applies:
            return None
        target_id = outcome.choice(self.QUESTION)
        if not target_id:
            return None
        return JevRecommendation(
            target_id=target_id,
            confidence=outcome.choice_probability(self.QUESTION),
            call_id=call_id,
            reason_code="jev_typed_decision",
        )


@dataclass(frozen=True)
class JevSelectionPolicy:
    enabled: bool = False
    scope: str = ""
    own_machine_only: bool = False
    recommender_location: str = "cloud"
    min_confidence: float = 0.8


@dataclass(frozen=True)
class FailoverPolicy:
    enabled: bool = False
    authorized_target_ids: tuple[str, ...] = ()
    max_attempts: int = 1
    cooldown_seconds: int = 300


@dataclass(frozen=True)
class ModelChoicePolicy:
    """Owner-controlled orchestration policy persisted outside provider secrets.

    This is deliberately default-off.  The typed-decision site is a separate
    privacy gate, so enabling Jev here never grants content disclosure by
    itself.  Likewise, failover targets are merely authorized candidates;
    runtime admission still checks readiness, location, billing and budget.
    """

    jev: JevSelectionPolicy = JevSelectionPolicy()
    failover: FailoverPolicy = FailoverPolicy()


def load_model_choice_policy(settings_service: object | None) -> ModelChoicePolicy:
    """Read a validated policy, failing closed for malformed persisted values."""

    if settings_service is None or not hasattr(settings_service, "get_value"):
        return ModelChoicePolicy()
    get = settings_service.get_value
    enabled = bool(get(MODEL_CHOICE_CONFIG_SECTION, "jev_enabled", False))
    scope = str(get(MODEL_CHOICE_CONFIG_SECTION, "jev_scope", "task") or "task")
    if scope not in JEV_SCOPES:
        scope = "task"
    try:
        confidence = float(get(MODEL_CHOICE_CONFIG_SECTION, "jev_min_confidence", 0.8))
    except (TypeError, ValueError):
        confidence = 0.8
    if not 0.5 <= confidence <= 1.0:
        confidence = 0.8
    raw_targets = get(MODEL_CHOICE_CONFIG_SECTION, "failover_target_ids", []) or []
    targets = (
        tuple(dict.fromkeys(str(value).strip() for value in raw_targets if str(value).strip()))
        if isinstance(raw_targets, list)
        else ()
    )
    try:
        attempts = int(get(MODEL_CHOICE_CONFIG_SECTION, "failover_max_attempts", 1))
    except (TypeError, ValueError):
        attempts = 1
    if not 1 <= attempts <= MAX_FAILOVER_ATTEMPTS:
        attempts = 1
    try:
        cooldown = int(get(MODEL_CHOICE_CONFIG_SECTION, "failover_cooldown_seconds", 300))
    except (TypeError, ValueError):
        cooldown = 300
    if not 0 <= cooldown <= MAX_FAILOVER_COOLDOWN_SECONDS:
        cooldown = 300
    return ModelChoicePolicy(
        jev=JevSelectionPolicy(
            enabled=enabled,
            scope=scope,
            own_machine_only=bool(
                get(MODEL_CHOICE_CONFIG_SECTION, "jev_own_machine_only", False)
            ),
            recommender_location="cloud",
            min_confidence=confidence,
        ),
        failover=FailoverPolicy(
            enabled=bool(get(MODEL_CHOICE_CONFIG_SECTION, "failover_enabled", False)),
            authorized_target_ids=targets,
            max_attempts=attempts,
            cooldown_seconds=cooldown,
        ),
    )


def model_choice_policy_status(settings_service: object | None) -> dict[str, Any]:
    policy = load_model_choice_policy(settings_service)
    return {
        "jev_enabled": policy.jev.enabled,
        "jev_scope": policy.jev.scope,
        "jev_own_machine_only": policy.jev.own_machine_only,
        "jev_min_confidence": policy.jev.min_confidence,
        "failover_enabled": policy.failover.enabled,
        "failover_target_ids": list(policy.failover.authorized_target_ids),
        "failover_max_attempts": policy.failover.max_attempts,
        "failover_cooldown_seconds": policy.failover.cooldown_seconds,
    }


class JevSelectionCoordinator:
    """Validate optional advice; AgntSpace remains the deciding orchestrator."""

    def __init__(self, selector: ModelSelectionService | None = None) -> None:
        self._selector = selector or ModelSelectionService()

    async def select(
        self,
        *,
        targets: Sequence[Mapping[str, Any]],
        selectors: SelectionSelectors,
        constraints: SelectionConstraints,
        policy: JevSelectionPolicy,
        recommender: JevTargetRecommender | None,
        state: Mapping[str, Any] | None = None,
        estimated_cost: Decimal | int | float | str = Decimal("0"),
        budget_scopes: Sequence[BudgetScope] = (),
    ) -> SelectionReceipt:
        binding = binding_selector(selectors)
        if binding is not None:
            return await self._selector.select(
                targets=targets,
                selectors=selectors,
                constraints=replace(constraints, jev_opted_in=False),
                estimated_cost=estimated_cost,
                budget_scopes=budget_scopes,
            )
        fallback = selectors.default.strip()
        if not fallback:
            raise SelectionRefused("no_approved_default")
        if policy.enabled and policy.own_machine_only:
            constraints = replace(
                constraints, allowed_locations=constraints.allowed_locations & {"this_machine"}
            )
        candidates = eligible_targets(targets, constraints)
        candidate_ids = tuple(str(target.get("id") or "") for target in candidates)

        async def approved_default(reason: str) -> SelectionReceipt:
            receipt = await self._selector.select(
                targets=targets,
                selectors=replace(selectors, jev=""),
                constraints=replace(constraints, jev_opted_in=False),
                estimated_cost=estimated_cost,
                budget_scopes=budget_scopes,
            )
            return replace(receipt, reason_code=reason, decision_reason=reason)

        if not policy.enabled:
            return await approved_default("jev_not_opted_in")
        if recommender is None:
            return await approved_default("jev_unavailable")
        if policy.own_machine_only and policy.recommender_location != "this_machine":
            return await approved_default("jev_blocked_local_only")
        if len(candidates) <= 1:
            return await approved_default("jev_skipped_single_candidate")

        recommendation = await recommender.recommend(
            candidates=candidates,
            state=dict(state or {}),
            scope=policy.scope,
        )
        if recommendation is None:
            return await approved_default("jev_inconclusive")
        if recommendation.target_id not in candidate_ids:
            return await approved_default("jev_recommendation_ineligible")
        if (
            recommendation.confidence is None
            or recommendation.confidence < policy.min_confidence
        ):
            return await approved_default("jev_confidence_below_threshold")
        receipt = await self._selector.select(
            targets=targets,
            selectors=replace(selectors, jev=recommendation.target_id),
            constraints=replace(constraints, jev_opted_in=True),
            estimated_cost=estimated_cost,
            budget_scopes=budget_scopes,
        )
        return replace(
            receipt,
            decision_call_id=recommendation.call_id or None,
            decision_confidence=recommendation.confidence,
            decision_reason=recommendation.reason_code,
        )

    async def failover(
        self,
        *,
        targets: Sequence[Mapping[str, Any]],
        current_target_id: str,
        failure_reason: str,
        attempted_target_ids: Sequence[str],
        constraints: SelectionConstraints,
        policy: FailoverPolicy,
        cooldown_target_ids: Sequence[str] = (),
    ) -> SelectionReceipt:
        guidance = recovery_for_reason(failure_reason)
        if not policy.enabled:
            raise SelectionRefused("failover_not_opted_in")
        if not guidance.failover_eligible:
            raise SelectionRefused("failure_not_failover_eligible")
        if len(tuple(attempted_target_ids)) >= max(0, policy.max_attempts):
            raise SelectionRefused("failover_limit_reached")
        eligible_ids = {
            str(target.get("id") or "")
            for target in eligible_targets(targets, constraints)
        }
        attempted = set(attempted_target_ids) | {current_target_id}
        cooling_down = set(cooldown_target_ids)
        chosen = next(
            (
                target_id
                for target_id in policy.authorized_target_ids
                if target_id in eligible_ids and target_id not in attempted
                and target_id not in cooling_down
            ),
            "",
        )
        if not chosen:
            raise SelectionRefused("no_authorized_failover_target")
        receipt = await self._selector.select(
            targets=targets,
            selectors=SelectionSelectors(explicit=chosen),
            constraints=replace(constraints, jev_opted_in=False),
        )
        return replace(
            receipt,
            selector_layer="failover",
            reason_code=f"failover_{failure_reason}",
            decision_reason=failure_reason,
        )
