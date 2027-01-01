"""Acquire, renew and release leases on Copilot deployments.

A deployment that has had a lease is stopped as soon as its last lease goes.
A Copilot deployment that never had a lease is not managed here and stays
until it is evicted.

A holder moving to a deployment that is still starting keeps its running
deployment until the new one runs, so a session always has one to chat with.

Every function here changes ``running_bots`` without awaiting, so each call
is atomic in the single-process model service.
"""

from datetime import datetime, timezone
from typing import Collection, Dict, Iterator, Optional, Set

import structlog

from rasa.model_manager.deployment_lease import Lease, is_lease_expired, lease_ttl
from rasa.model_manager.deployment_metadata import DeploymentKind
from rasa.model_manager.runner_service import (
    BotSession,
    BotSessionStatus,
    terminate_bot,
)

structlogger = structlog.get_logger()


class LeaseNotAllowedError(Exception):
    """Raised when a deployment cannot take a lease."""


def acquire_lease(
    running_bots: Dict[str, BotSession],
    deployment: BotSession,
    holder: str,
    now: Optional[datetime] = None,
) -> Lease:
    """Give ``holder`` a lease on ``deployment``, or renew the one it has.

    A new lease moves the holder off the agent's other Copilot deployments;
    one left without a lease is stopped. On a starting deployment the holder
    keeps its running one until :func:`complete_lease_handovers` sees the new
    one run. A renewal moves nothing.

    Raises:
        LeaseNotAllowedError: If the deployment is not a Copilot deployment or
            has stopped.
    """
    _ensure_can_be_leased(deployment)
    now = now or datetime.now(timezone.utc)
    current = deployment.leases.get(holder)
    lease = Lease(
        holder=holder,
        acquired_at=current.acquired_at if current else now,
        expires_at=now + lease_ttl(),
    )
    deployment.leases[holder] = lease
    if current is None:
        _move_holder(running_bots, deployment, holder)
    structlogger.info(
        "model_runner.lease_acquired",
        deployment_id=deployment.deployment_id,
        holder=holder,
        renewed=current is not None,
    )
    return lease


def release_lease(deployment: BotSession, holder: str) -> None:
    """Remove ``holder``'s lease and stop the deployment if it was the last one.

    Does nothing when ``holder`` has no lease, so a never-leased deployment
    keeps running.
    """
    deployment.pending_handovers.discard(holder)
    if deployment.leases.pop(holder, None) is None:
        return
    structlogger.info(
        "model_runner.lease_released",
        deployment_id=deployment.deployment_id,
        holder=holder,
    )
    if not deployment.leases:
        terminate_bot(deployment)


def release_holder(
    running_bots: Dict[str, BotSession], holder: str, agent: str
) -> None:
    """Release ``holder``'s leases on every deployment of ``agent``."""
    for deployment in list(running_bots.values()):
        if deployment.deployment_metadata.agent == agent:
            release_lease(deployment, holder)


def release_other_leases(
    running_bots: Dict[str, BotSession],
    holders: Collection[str],
    agent: Optional[str],
    deployment_id: str,
) -> None:
    """Release ``holders``' leases on the agent's other Copilot deployments."""
    for holder in holders:
        for other in _other_deployments_leased_by(
            running_bots, holder, agent, deployment_id
        ):
            release_lease(other, holder)


def complete_lease_handovers(running_bots: Dict[str, BotSession]) -> None:
    """Finish the moves of holders whose new deployment is done starting.

    A running deployment releases its holders' other leases. A stopped one
    loses their leases instead, and they keep the deployments they had.
    """
    for deployment in list(running_bots.values()):
        if (
            not deployment.pending_handovers
            or deployment.status == BotSessionStatus.QUEUED
        ):
            continue
        holders = sorted(deployment.pending_handovers)
        deployment.pending_handovers.clear()
        if deployment.status == BotSessionStatus.RUNNING:
            release_other_leases(
                running_bots,
                holders,
                deployment.deployment_metadata.agent,
                deployment.deployment_id,
            )
        else:
            for holder in holders:
                deployment.leases.pop(holder, None)
        structlogger.info(
            "model_runner.lease_handover_completed",
            deployment_id=deployment.deployment_id,
            holders=holders,
            moved=deployment.status == BotSessionStatus.RUNNING,
        )


def deployments_stopped_by_leases(
    running_bots: Dict[str, BotSession],
    holders: Collection[str],
    agent: Optional[str],
    deployment_id: str,
) -> Set[str]:
    """Return the ids of the agent's alive deployments that only ``holders`` lease.

    These stop if ``holders`` move to ``deployment_id``, so auto-deploy counts
    their slots as free.
    """
    return {
        other.deployment_id
        for holder in holders
        for other in _other_deployments_leased_by(
            running_bots, holder, agent, deployment_id
        )
        if other.is_status_indicating_alive() and set(other.leases) <= set(holders)
    }


def expire_leases(
    running_bots: Dict[str, BotSession], now: Optional[datetime] = None
) -> None:
    """Drop expired leases and stop deployments left without a lease."""
    now = now or datetime.now(timezone.utc)
    for deployment in list(running_bots.values()):
        expired_holders = [
            lease.holder
            for lease in deployment.leases.values()
            if is_lease_expired(lease, deployment.last_active_at, now)
        ]
        for holder in expired_holders:
            structlogger.info(
                "model_runner.lease_expired",
                deployment_id=deployment.deployment_id,
                holder=holder,
            )
            release_lease(deployment, holder)


def _move_holder(
    running_bots: Dict[str, BotSession], deployment: BotSession, holder: str
) -> None:
    """Move ``holder`` onto ``deployment`` from the agent's other deployments."""
    agent = deployment.deployment_metadata.agent
    if deployment.status == BotSessionStatus.RUNNING:
        release_other_leases(running_bots, [holder], agent, deployment.deployment_id)
        return
    deployment.pending_handovers.add(holder)
    for other in _other_deployments_leased_by(
        running_bots, holder, agent, deployment.deployment_id
    ):
        if other.status != BotSessionStatus.RUNNING:
            release_lease(other, holder)


def _ensure_can_be_leased(deployment: BotSession) -> None:
    """Raise ``LeaseNotAllowedError`` unless ``deployment`` may take a lease."""
    if deployment.deployment_metadata.kind != DeploymentKind.COPILOT:
        raise LeaseNotAllowedError("Only Copilot deployments can be leased.")
    if deployment.status == BotSessionStatus.STOPPED:
        raise LeaseNotAllowedError("A stopped deployment cannot be leased.")


def _other_deployments_leased_by(
    running_bots: Dict[str, BotSession],
    holder: str,
    agent: Optional[str],
    deployment_id: str,
) -> Iterator[BotSession]:
    """Yield the agent's other Copilot deployments that ``holder`` leases."""
    if agent is None:
        return
    for other in list(running_bots.values()):
        if (
            other.deployment_id != deployment_id
            and holder in other.leases
            and other.deployment_metadata.agent == agent
            and other.deployment_metadata.kind == DeploymentKind.COPILOT
        ):
            yield other
