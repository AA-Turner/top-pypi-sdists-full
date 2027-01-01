"""Keep a Copilot session's deployment leased while one of its runs is going.

Between runs nothing renews the lease, so an idle session lets it expire. A
closed session releases its leases at once with :func:`release_leases`. The
cadence follows the lease's own expiry, so any lease TTL works.
"""

import asyncio
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timedelta, timezone
from typing import AsyncIterator, Callable, List, Optional

import structlog

from rasa.builder.copilot.deployment import ModelServiceAccess
from rasa.builder.runtime.client import RuntimeClient
from rasa.builder.runtime.errors import (
    DeploymentNotFound,
    LeaseRefused,
    RuntimeAuthError,
    RuntimeClientError,
)
from rasa.builder.runtime.models import DeploymentSummary

structlogger = structlog.get_logger()

_STOPPED_STATUS = "stopped"
# Renew when a third of the remaining lease time has passed, so two renewals can
# fail before the lease expires.
_RENEWAL_FRACTION = 3
_MIN_RENEWAL_INTERVAL = timedelta(seconds=5)
_MAX_RENEWAL_INTERVAL = timedelta(minutes=10)
# How soon to look again when the session holds no lease yet: a training from
# the previous turn may finish and lease its deployment during this run.
_UNLEASED_RECHECK_INTERVAL = timedelta(seconds=30)


class LeaseRenewer:
    """Renews every lease one holder has on one agent's Copilot deployments."""

    def __init__(
        self,
        model_service: ModelServiceAccess,
        agent_id: str,
        lease_holder: str,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        """Create a renewer for ``lease_holder``'s leases on ``agent_id``."""
        self._model_service = model_service
        self._agent_id = agent_id
        self._lease_holder = lease_holder
        self._now = now

    @asynccontextmanager
    async def keep_alive(self) -> AsyncIterator[None]:
        """Renew in the background until the block exits, never delaying or failing it.

        A failed renewal is retried; a rejected credential or an unexpected error
        stops renewing.
        """
        task = asyncio.create_task(self._renew_until_cancelled())
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    async def renew(self) -> timedelta:
        """Renew the holder's leases once and return how long to wait for the next.

        Raises:
            RuntimeAuthError: If the model service rejects the credential.
            RuntimeClientError: If the model service cannot list deployments.
        """
        async with RuntimeClient(
            self._model_service.url, self._model_service.authorization
        ) as client:
            held = _held_deployments(
                await client.list_deployments(self._agent_id), self._lease_holder
            )
            expiries = [
                expires_at
                for deployment in held
                if (expires_at := await self._renew_one(client, deployment))
            ]
        if not expiries:
            return _UNLEASED_RECHECK_INTERVAL
        return self._interval_until(min(expiries))

    async def _renew_until_cancelled(self) -> None:
        while True:
            try:
                interval = await self.renew()
            except RuntimeAuthError:
                structlogger.warning(
                    "copilot.lease_renewal.credential_rejected",
                    lease_holder=self._lease_holder,
                )
                return
            except RuntimeClientError as exc:
                structlogger.warning(
                    "copilot.lease_renewal.failed",
                    lease_holder=self._lease_holder,
                    error=str(exc),
                )
                interval = _UNLEASED_RECHECK_INTERVAL
            except Exception:
                # Never fail the block it guards: stop renewing, the lease expires.
                structlogger.exception(
                    "copilot.lease_renewal.stopped",
                    lease_holder=self._lease_holder,
                )
                return
            await asyncio.sleep(interval.total_seconds())

    async def _renew_one(
        self, client: RuntimeClient, deployment: DeploymentSummary
    ) -> Optional[datetime]:
        """Renew the lease on one deployment; None if the deployment went away."""
        try:
            lease = await client.acquire_lease(
                deployment.deployment_id, self._lease_holder
            )
        except (DeploymentNotFound, LeaseRefused):
            return None
        structlogger.debug(
            "copilot.lease_renewal.renewed",
            deployment_id=deployment.deployment_id,
            lease_holder=self._lease_holder,
        )
        return lease.expires_at

    def _interval_until(self, expires_at: datetime) -> timedelta:
        remaining = expires_at - self._now()
        interval = remaining / _RENEWAL_FRACTION
        return max(_MIN_RENEWAL_INTERVAL, min(interval, _MAX_RENEWAL_INTERVAL))


async def release_leases(
    model_service: ModelServiceAccess, agent_id: str, lease_holder: str
) -> None:
    """End ``lease_holder``'s use of ``agent_id``'s deployments.

    Releases its leases, and drops it from trainings still running so they are
    not deployed for a session that ended.

    Raises:
        RuntimeAuthError: If the model service rejects the credential.
        RuntimeClientError: If the model service fails.
    """
    async with RuntimeClient(model_service.url, model_service.authorization) as client:
        await client.release_holder(lease_holder, agent_id)
    structlogger.info("copilot.lease_renewal.released", lease_holder=lease_holder)


def _held_deployments(
    deployments: List[DeploymentSummary], lease_holder: str
) -> List[DeploymentSummary]:
    """Return the deployments that are not stopped and that ``lease_holder`` leases."""
    return [
        deployment
        for deployment in deployments
        if deployment.status != _STOPPED_STATUS
        and any(lease.holder == lease_holder for lease in deployment.leases)
    ]
