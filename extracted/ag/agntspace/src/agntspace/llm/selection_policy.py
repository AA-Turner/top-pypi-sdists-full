"""Versioned, provider-neutral model selection and budget admission.

This module is deliberately independent of provider construction and execution.
The existing :class:`ModelRouter` remains authoritative for tier resolution,
assignments, free-model mappings and Auto behavior.  Callers present those
already-resolved selectors here; this service applies the binding MCA1
precedence, checks the selected target against current catalogue facts and
reserves estimated spend before any context is disclosed or inference starts.

An ineligible higher-precedence selector is refused.  It never silently falls
through to a cheaper, cloud, local or Jev target, because that would rewrite the
user's choice and audit trail.  Fallback after a classified failure is a
separate MCA1-07 operation and is intentionally absent here.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, Protocol

SELECTION_POLICY_VERSION = 1

_SELECTOR_ORDER = (  # arch:deterministic — binding selector precedence from docs/architecture-model-choice-and-jev.md
    "explicit",
    "workflow_step",
    "skill",
    "workflow",
    "agent",
    "slot",
)
_KNOWN_LOCATIONS = frozenset({"cloud", "this_machine", "remote_node", "unknown"})  # arch:deterministic — target catalogue vocabulary
_KNOWN_BILLING = frozenset({"api", "subscription", "free", "unknown"})  # arch:deterministic — target catalogue vocabulary
_CAPABILITY_OK = frozenset({"reliable", "patched", "supported", "available", True})  # arch:deterministic — accepted capability evidence vocabulary


class SelectionRefused(ValueError):
    """The winning selector cannot be admitted under the current policy."""

    def __init__(self, reason_code: str, detail: str = "") -> None:
        super().__init__(detail or reason_code)
        self.reason_code = reason_code
        self.detail = detail


@dataclass(frozen=True)
class SelectionSelectors:
    """Resolved target references in binding precedence order.

    Values should be stable target IDs.  A legacy model name is accepted only
    when it identifies exactly one current target; ambiguous names fail closed.
    """

    explicit: str = ""
    workflow_step: str = ""
    skill: str = ""
    workflow: str = ""
    agent: str = ""
    slot: str = ""
    jev: str = ""
    default: str = ""


@dataclass(frozen=True)
class SelectionConstraints:
    allowed_locations: frozenset[str] = field(default_factory=lambda: _KNOWN_LOCATIONS)
    allowed_billing: frozenset[str] = field(default_factory=lambda: _KNOWN_BILLING)
    required_capabilities: frozenset[str] = field(default_factory=frozenset)
    jev_opted_in: bool = False


@dataclass(frozen=True)
class BudgetScope:
    """One independently configured budget ceiling (task/project/account)."""

    key: str
    limit: Decimal
    spent: Decimal = Decimal("0")


@dataclass(frozen=True)
class BudgetReservation:
    id: str
    amount: Decimal
    scopes: tuple[str, ...]


@dataclass(frozen=True)
class SelectionReceipt:
    policy_version: int
    requested_ref: str
    actual_target_id: str
    actual_model: str
    selector_layer: str
    billing: str
    location: str
    machine: str | None
    readiness: str
    reason_code: str
    reservation_id: str | None = None
    decision_call_id: str | None = None
    decision_confidence: float | None = None
    decision_reason: str = ""


def _money(value: Decimal | int | float | str) -> Decimal:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise SelectionRefused("invalid_budget_amount", str(value)) from exc
    if not amount.is_finite() or amount < 0:
        raise SelectionRefused("invalid_budget_amount", str(value))
    return amount


class BudgetReservationService:
    """Process-local atomic reservations for all applicable budget scopes.

    Durable multi-process reservations belong with the future execution store;
    this implementation establishes the contract and prevents concurrent tasks
    in one process from independently admitting the same remaining allowance.
    """

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._reserved_by_scope: dict[str, Decimal] = {}
        self._reservations: dict[str, BudgetReservation] = {}

    async def reserve(
        self,
        amount: Decimal | int | float | str,
        scopes: Sequence[BudgetScope],
    ) -> BudgetReservation | None:
        estimate = _money(amount)
        if not scopes or estimate == 0:
            return None
        keys = [scope.key.strip() for scope in scopes]
        if any(not key for key in keys) or len(set(keys)) != len(keys):
            raise SelectionRefused("invalid_budget_scope")

        async with self._lock:
            for scope in scopes:
                limit = _money(scope.limit)
                spent = _money(scope.spent)
                reserved = self._reserved_by_scope.get(scope.key, Decimal("0"))
                if spent + reserved + estimate > limit:
                    raise SelectionRefused("budget_exceeded", scope.key)
            reservation = BudgetReservation(
                id=uuid.uuid4().hex,
                amount=estimate,
                scopes=tuple(keys),
            )
            self._reservations[reservation.id] = reservation
            for key in keys:
                self._reserved_by_scope[key] = self._reserved_by_scope.get(key, Decimal("0")) + estimate
            return reservation

    async def release(self, reservation_id: str) -> bool:
        async with self._lock:
            reservation = self._reservations.pop(reservation_id, None)
            if reservation is None:
                return False
            for key in reservation.scopes:
                remaining = self._reserved_by_scope.get(key, Decimal("0")) - reservation.amount
                if remaining > 0:
                    self._reserved_by_scope[key] = remaining
                else:
                    self._reserved_by_scope.pop(key, None)
            return True

    async def settle(
        self,
        reservation_id: str,
        actual_amount: Decimal | int | float | str,
    ) -> bool:
        """Consume an active reservation after a successful recorded call.

        The process-local backend only needs to remove the held allowance; the
        durable backend additionally retains the actual amount for audit.  The
        amount is still validated here so both implementations fail the same
        way and callers cannot settle malformed or negative costs.
        """
        _money(actual_amount)
        return await self.release(reservation_id)

    async def reserved(self, scope_key: str) -> Decimal:
        async with self._lock:
            return self._reserved_by_scope.get(scope_key, Decimal("0"))

    async def spent(self, scope_key: str) -> Decimal:
        """Process-local reservations do not retain a settled ledger."""
        return Decimal("0")


class ReservationBackend(Protocol):
    async def reserve(
        self,
        amount: Decimal | int | float | str,
        scopes: Sequence[BudgetScope],
    ) -> BudgetReservation | None: ...

    async def release(self, reservation_id: str) -> bool: ...

    async def settle(
        self,
        reservation_id: str,
        actual_amount: Decimal | int | float | str,
    ) -> bool: ...

    async def spent(self, scope_key: str) -> Decimal: ...


def _winning_selector(selectors: SelectionSelectors, *, jev_opted_in: bool) -> tuple[str, str]:
    for layer in _SELECTOR_ORDER:
        ref = getattr(selectors, layer).strip()
        if ref:
            return layer, ref
    if jev_opted_in and selectors.jev.strip():
        return "jev", selectors.jev.strip()
    if selectors.default.strip():
        return "default", selectors.default.strip()
    raise SelectionRefused("no_target_selected")


def _target_for_ref(targets: Sequence[Mapping[str, Any]], ref: str) -> Mapping[str, Any]:
    exact = [target for target in targets if str(target.get("id") or "") == ref]
    if len(exact) == 1:
        return exact[0]
    by_model = [target for target in targets if str(target.get("model") or "") == ref]
    if len(by_model) == 1:
        return by_model[0]
    if len(by_model) > 1:
        raise SelectionRefused("ambiguous_legacy_model", ref)
    raise SelectionRefused("target_not_found", ref)


def supports_capability(target: Mapping[str, Any], capability: str) -> bool:
    caps = target.get("capabilities")
    return isinstance(caps, Mapping) and caps.get(capability) in _CAPABILITY_OK


def _validate_target(target: Mapping[str, Any], constraints: SelectionConstraints) -> None:
    readiness = str(target.get("readiness") or "unknown")
    if readiness != "ready" or not bool(target.get("selectable", False)):
        raise SelectionRefused(f"target_{readiness}", str(target.get("id") or ""))

    location = str(target.get("location") or "unknown")
    if location not in constraints.allowed_locations:
        raise SelectionRefused("location_not_allowed", location)
    billing = str(target.get("billing") or "unknown")
    if billing not in constraints.allowed_billing:
        raise SelectionRefused("billing_not_allowed", billing)

    for capability in constraints.required_capabilities:
        if not supports_capability(target, capability):
            raise SelectionRefused("capability_not_supported", capability)


def binding_selector(selectors: SelectionSelectors) -> tuple[str, str] | None:
    """The user/assignment layer that must prevent a Jev call, if any."""
    for layer in _SELECTOR_ORDER:
        ref = getattr(selectors, layer).strip()
        if ref:
            return layer, ref
    return None


def eligible_targets(
    targets: Sequence[Mapping[str, Any]],
    constraints: SelectionConstraints,
) -> tuple[Mapping[str, Any], ...]:
    """Filter candidates without weakening any normal admission check."""
    eligible: list[Mapping[str, Any]] = []
    for target in targets:
        try:
            _validate_target(target, constraints)
        except SelectionRefused:
            continue
        eligible.append(target)
    return tuple(eligible)


class ModelSelectionService:
    """Select one eligible target and optionally reserve its estimated spend."""

    def __init__(self, reservations: ReservationBackend | None = None) -> None:
        self._reservations = reservations or BudgetReservationService()

    async def select(
        self,
        *,
        targets: Sequence[Mapping[str, Any]],
        selectors: SelectionSelectors,
        constraints: SelectionConstraints | None = None,
        estimated_cost: Decimal | int | float | str = Decimal("0"),
        budget_scopes: Sequence[BudgetScope] = (),
    ) -> SelectionReceipt:
        policy = constraints or SelectionConstraints()
        layer, requested_ref = _winning_selector(selectors, jev_opted_in=policy.jev_opted_in)
        target = _target_for_ref(targets, requested_ref)
        _validate_target(target, policy)
        reservation = await self._reservations.reserve(estimated_cost, budget_scopes)
        return SelectionReceipt(
            policy_version=SELECTION_POLICY_VERSION,
            requested_ref=requested_ref,
            actual_target_id=str(target.get("id") or ""),
            actual_model=str(target.get("model") or ""),
            selector_layer=layer,
            billing=str(target.get("billing") or "unknown"),
            location=str(target.get("location") or "unknown"),
            machine=str(target.get("machine")) if target.get("machine") is not None else None,
            readiness=str(target.get("readiness") or "unknown"),
            reason_code=f"selected_{layer}",
            reservation_id=reservation.id if reservation else None,
        )

    async def release(self, reservation_id: str) -> bool:
        return await self._reservations.release(reservation_id)

    async def settle(
        self,
        reservation_id: str,
        actual_amount: Decimal | int | float | str,
    ) -> bool:
        return await self._reservations.settle(reservation_id, actual_amount)
