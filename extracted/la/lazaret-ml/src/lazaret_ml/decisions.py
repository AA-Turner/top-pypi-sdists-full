"""The run report and the approve and reject decisions, shared by the CLI and the web UI.

Both front ends go through these functions, so they apply the same rules: the person
deciding must be listed in ``approvals.approvers`` and give a reason, the run is read
back with its MAC checked, and a promoted or rejected run, or one whose publication has
started, cannot be decided on again. Each decision is appended to the run's decision log
under its lock (see :class:`RunStore`), so two people deciding at once both count, and
a pipeline process saving an older copy of the run cannot undo either.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from typing import Any, Literal

from lazaret_ml import coverage
from lazaret_ml.config import ApprovalsConfig, Settings
from lazaret_ml.runs import (
    MIN_STATE_KEY,
    STATE_KEY_NAME,
    Approval,
    Check,
    Rejection,
    RunState,
    RunStateError,
    RunStore,
    Status,
    StepId,
)


def open_store(settings: Settings) -> RunStore:
    """The run store from the config, keyed with the state key if one is set."""
    runs_dir = settings.config.runs_dir
    if not runs_dir.is_absolute():
        runs_dir = settings.config_path.parent / runs_dir
    key = settings.secrets.get(STATE_KEY_NAME)
    if key is not None and len(key) < MIN_STATE_KEY:
        raise RunStateError(f"{STATE_KEY_NAME} must be at least {MIN_STATE_KEY} characters")
    return RunStore(runs_dir, key)


class DecisionError(Exception):
    """A decision that cannot be made, with the reason to show."""


# Where a run stands, for scripts (``decision`` in --json, and the exit status).
DECISIONS = (
    "promoted",  # in the trusted bucket
    "promotable",  # nothing blocks it; promote has not run or not finished
    "needs-review",  # only warnings that need sign-off block it
    "waiting",  # a step has not run yet (the GPU test with no provider), nothing failed
    "failed",  # a failed or skipped check, testing mode, or no pinned commit
    "stopped",  # the run stopped early (the Hub could not be read, ...)
    "rejected",  # a reviewer rejected it; final
)


def decision(run: RunState, approvals: ApprovalsConfig) -> str:
    """One of :data:`DECISIONS`."""
    if run.promoted is not None:
        return "promoted"
    if run.rejected is not None:
        return "rejected"
    if run.stopped is not None:
        return "stopped"
    blockers = run.promotion_blockers(approvals.required, approvals.approvers, approvals.keys)
    if not blockers:
        return "promotable"
    short = run.unsigned(approvals.required, approvals.approvers, approvals.keys)
    others = blockers[:-1] if short else blockers
    if not others:
        return "needs-review"
    waiting = {Status.PENDING, Status.RUNNING}
    if all(
        b.startswith("step ")
        and any(b == f"step {s.id} is {s.status.value}" for s in run.steps if s.status in waiting)
        for b in others
    ):
        return "waiting"
    return "failed"


def run_report(run: RunState, approvals: ApprovalsConfig) -> dict[str, Any]:
    """The run as JSON, plus whether it can be promoted, what blocks it, and where it
    stands (``decision``)."""
    blockers = run.promotion_blockers(approvals.required, approvals.approvers, approvals.keys)
    data: dict[str, Any] = run.model_dump(mode="json")
    data["promotable"] = not blockers
    data["blockers"] = blockers
    data["decision"] = decision(run, approvals)
    if run.rejected is not None:
        data["rejection_signature"] = rejection_signature(run, approvals)
    data["review"] = run.review_progress(approvals.required, approvals.approvers, approvals.keys)
    data["coverage"] = coverage.report(run)
    return data


def decider(approvals: ApprovalsConfig, who: str | None, reason: str) -> str:
    """The person deciding, who must be listed in approvals.approvers."""
    who = (who or "").strip()
    if not who:
        raise DecisionError("say who is deciding")
    if not reason.strip():
        raise DecisionError("give a reason")
    listed = {a.strip().lower() for a in approvals.approvers}
    if who.lower() not in listed:
        raise DecisionError(f"{who} is not listed in approvals.approvers")
    return who


def load_for_decision(store: RunStore, run_id: str) -> RunState:
    """A run that can still be decided on, read back with its MAC checked."""
    try:
        run = store.load(run_id, require_mac=True)
    except RunStateError as exc:
        raise DecisionError(str(exc)) from exc
    if run.promoted is not None:
        raise DecisionError("this run is already promoted")
    if run.rejected is not None:
        raise DecisionError(f"this run was rejected by {run.rejected.by}")
    if run.reservation is not None:
        raise DecisionError(
            f"publication of this run started at {run.reservation.at:%Y-%m-%d %H:%M:%S} UTC; "
            "it can no longer be approved or rejected"
        )
    return run


def _check_key(approvals: ApprovalsConfig, who: str, private_key: str | None, action: str) -> None:
    if approvals.keys:
        from lazaret_ml.approver_keys import KEY_ENV, ApproverKeyError, public_of

        if not (private_key or "").strip():
            raise DecisionError(
                f"team mode: set {KEY_ENV} to your own approver key to {action} as {who}"
            )
        try:
            mine = public_of(private_key or "")
        except ApproverKeyError as exc:
            raise DecisionError(f"{KEY_ENV}: {exc}") from None
        if mine != approvals.keys.get(who.strip().lower()):
            raise DecisionError(f"{KEY_ENV} is not the key listed for {who}")


def approve(
    store: RunStore,
    approvals: ApprovalsConfig,
    run_id: str,
    who: str | None,
    reason: str,
    checks: Sequence[str] = (),
    routine: bool = False,
    private_key: str | None = None,
) -> tuple[RunState, list[tuple[StepId, Check]]]:
    """Sign off warnings as they are now: those named in ``checks`` ("step/check"), and
    with ``routine`` every routine one (a check that could not apply). Returns the run and
    what was signed off. Each suspicious warning has to be named on its own.

    In team mode (``approvals.keys``) the approval is signed with ``private_key``, which
    must be the approver's own (it must match their public key); without it the approval
    is refused, since it would not count."""
    who = decider(approvals, who, reason)
    _check_key(approvals, who, private_key, "approve")
    signed: list[tuple[StepId, Check]] = []

    def make(run: RunState) -> dict[str, Any]:
        """Built under the run's lock, from the state the decision is written against."""
        warnings = run.warnings()
        if not warnings:
            raise DecisionError("this run has no warnings to sign off")
        if not checks and not routine:
            raise DecisionError("name the warnings to sign off, or choose the routine ones")
        by_label = {check.label(step_id): (step_id, check) for step_id, check in warnings}
        unknown = [c for c in checks if c not in by_label]
        if unknown:
            raise DecisionError(
                f"not a current warning: {', '.join(unknown)}; warnings are {', '.join(by_label)}"
            )
        chosen = [by_label[c] for c in dict.fromkeys(checks)]
        if routine:
            chosen += [w for w in warnings if w[1].routine and w not in chosen]
        if not chosen:
            raise DecisionError("this run has no routine warnings")
        new = [
            w
            for w in chosen
            if who.lower() not in run.approvers_of(w[0], w[1], [who], approvals.keys)
        ]
        if not new:
            raise DecisionError(f"{who} has already signed off these warnings")
        signed[:] = new
        approval = Approval(
            by=who,
            at=datetime.now(UTC),
            reason=reason.strip(),
            covers=[check.key(step_id) for step_id, check in new],
            checks=[check.label(step_id) for step_id, check in new],
            warnings_digest=run.warnings_digest(),
            findings=[f for _, check in new for f in check.findings],
        )
        if approvals.keys:
            from lazaret_ml.approver_keys import sign

            approval.signature = sign(run, approval, private_key or "")
        return approval.model_dump(mode="json")

    return _decide(store, run_id, "approval", make), signed


def _decide(
    store: RunStore,
    run_id: str,
    kind: Literal["approval", "rejection"],
    make: Callable[[RunState], dict[str, Any]],
) -> RunState:
    try:
        return store.decide(run_id, kind, make)
    except RunStateError as exc:
        raise DecisionError(str(exc)) from exc


def rejection_signature(run: RunState, approvals: ApprovalsConfig) -> str:
    """Report attribution separately from the permanent promotion block."""
    from lazaret_ml.approver_keys import findings_digest, verify

    rejected = run.rejected
    if rejected is None or not rejected.signature:
        return "unsigned"
    public = approvals.keys.get(rejected.by.strip().lower())
    if not public:
        return "unknown-key"
    if not verify(run, rejected, public):
        return "invalid"
    if rejected.findings_digest != findings_digest(run):
        return "findings-changed"
    return "verified"


def reject(
    store: RunStore,
    approvals: ApprovalsConfig,
    run_id: str,
    who: str | None,
    reason: str,
    private_key: str | None = None,
) -> RunState:
    """Reject a run: it can never be promoted. This cannot be undone."""
    who = decider(approvals, who, reason)

    _check_key(approvals, who, private_key, "reject")

    def make(run: RunState) -> dict[str, Any]:
        rejection = Rejection(by=who, at=datetime.now(UTC), reason=reason.strip())
        if approvals.keys:
            from lazaret_ml.approver_keys import findings_digest, sign

            rejection.revision = run.revision
            rejection.findings_digest = findings_digest(run)
            rejection.signature = sign(run, rejection, private_key or "")
        return rejection.model_dump(mode="json", exclude_defaults=True)

    return _decide(store, run_id, "rejection", make)
