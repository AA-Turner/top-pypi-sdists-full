"""Explicit ownership and budget admission for every native inference call.

The routing provider is the last shared boundary before prompts leave the
process.  Keeping admission here covers chat, tool loops, classifiers and
background workers without relying on each caller remembering a budget check.
Only identifier metadata is stored in the context; prompts never enter it.
"""

from __future__ import annotations

import contextvars
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal

from agntspace.llm.selection_policy import BudgetReservation, BudgetScope, ReservationBackend

_RELATIONSHIPS = frozenset({  # arch:deterministic — closed audit vocabulary, not routing strategy
    "foreground", "dependent", "independent",
})


@dataclass(frozen=True)
class BudgetOwnership:
    """Who owns spend and whether it belongs to foreground work."""

    account_id: str = "owner"
    task_id: str = ""
    project_id: str = ""
    relationship: str = "independent"
    task_limit: Decimal | None = None
    task_spent: Decimal = Decimal("0")
    project_limit: Decimal | None = None
    project_spent: Decimal = Decimal("0")

    def normalized(self) -> BudgetOwnership:
        relationship = self.relationship.strip().lower()
        if relationship not in _RELATIONSHIPS:
            raise ValueError(f"invalid budget relationship: {self.relationship}")
        account = self.account_id.strip()
        if not account:
            raise ValueError("budget account_id is required")
        return BudgetOwnership(
            account_id=account[:240],
            task_id=self.task_id.strip()[:240],
            project_id=self.project_id.strip()[:240],
            relationship=relationship,
            task_limit=self.task_limit,
            task_spent=self.task_spent,
            project_limit=self.project_limit,
            project_spent=self.project_spent,
        )


_ownership_var: contextvars.ContextVar[BudgetOwnership | None] = contextvars.ContextVar(
    "inference_budget_ownership", default=None,
)
_shared_admission: InferenceBudgetAdmission | None = None


def current_budget_ownership() -> BudgetOwnership:
    """Return explicit ownership, defaulting legacy callers to independent."""
    ownership = _ownership_var.get()
    return (ownership or BudgetOwnership()).normalized()


def set_budget_ownership(ownership: BudgetOwnership) -> contextvars.Token:
    """Bind ownership for the current async task until its caller resets it."""
    return _ownership_var.set(ownership.normalized())


@contextmanager
def budget_ownership_scope(ownership: BudgetOwnership) -> Iterator[BudgetOwnership]:
    normalized = ownership.normalized()
    token = _ownership_var.set(normalized)
    try:
        yield normalized
    finally:
        _ownership_var.reset(token)


class InferenceBudgetAdmission:
    """Atomic account/task/project reservation immediately before disclosure."""

    def __init__(
        self,
        reservations: ReservationBackend,
        cost_tracker: object,
        policy_supplier: Callable[[], Mapping[str, object]] | None = None,
    ) -> None:
        self._reservations = reservations
        self._cost_tracker = cost_tracker
        self._policy_supplier = policy_supplier

    def _policy(self) -> Mapping[str, object]:
        if self._policy_supplier is None:
            return {}
        policy = self._policy_supplier()
        return policy if isinstance(policy, Mapping) else {}

    @staticmethod
    def _optional_limit(value: object) -> Decimal | None:
        if value is None or value == "":
            return None
        limit = Decimal(str(value))
        return limit if limit > 0 else None

    async def reserve(self, estimate: Decimal) -> BudgetReservation | None:
        if estimate <= 0:
            return None
        ownership = current_budget_ownership()
        policy = self._policy()
        snapshot = await self._cost_tracker.check_budget()
        if not bool(snapshot.get("enforce_budget", True)):
            return None
        scopes: list[BudgetScope] = []
        daily_limit = Decimal(str(snapshot.get("daily_budget", 0) or 0))
        monthly_limit = Decimal(str(snapshot.get("monthly_budget", 0) or 0))
        if daily_limit > 0:
            scopes.append(BudgetScope(
                key=f"account:{ownership.account_id}:day",
                limit=daily_limit,
                spent=Decimal(str(snapshot.get("daily_cost", 0) or 0)),
            ))
        if monthly_limit > 0:
            scopes.append(BudgetScope(
                key=f"account:{ownership.account_id}:month",
                limit=monthly_limit,
                spent=Decimal(str(snapshot.get("monthly_cost", 0) or 0)),
            ))
        task_limit = ownership.task_limit
        if task_limit is None:
            policy_key = (
                "independent_task_budget"
                if ownership.relationship == "independent"
                else "task_budget"
            )
            task_limit = self._optional_limit(policy.get(policy_key))
        if ownership.task_id and task_limit is not None:
            task_key = f"task:{ownership.task_id}"
            scopes.append(BudgetScope(
                key=task_key,
                limit=task_limit,
                spent=ownership.task_spent + await self._reservations.spent(task_key),
            ))
        project_limit = ownership.project_limit
        if project_limit is None and ownership.project_id:
            project_limits = policy.get("project_budgets")
            if isinstance(project_limits, Mapping):
                project_limit = self._optional_limit(project_limits.get(ownership.project_id))
        if ownership.project_id and project_limit is not None:
            project_key = f"project:{ownership.project_id}"
            scopes.append(BudgetScope(
                key=project_key,
                limit=project_limit,
                spent=ownership.project_spent + await self._reservations.spent(project_key),
            ))
        return await self._reservations.reserve(estimate, scopes)

    async def settle(self, reservation: BudgetReservation | None, actual: Decimal) -> None:
        if reservation is not None:
            await self._reservations.settle(reservation.id, actual)

    async def release(self, reservation: BudgetReservation | None) -> None:
        if reservation is not None:
            await self._reservations.release(reservation.id)


def set_shared_inference_budget_admission(
    admission: InferenceBudgetAdmission | None,
) -> None:
    """Install one process-wide admission service for non-chat inference paths."""
    global _shared_admission
    _shared_admission = admission


def shared_inference_budget_admission() -> InferenceBudgetAdmission | None:
    return _shared_admission
