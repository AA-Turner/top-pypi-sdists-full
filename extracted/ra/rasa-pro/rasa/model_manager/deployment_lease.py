"""A caller's claim that it still uses a Copilot deployment."""

import re
from datetime import datetime, timedelta
from typing import Any

from pydantic import BaseModel, ConfigDict

from rasa.model_manager import config

LEASE_HOLDER_FIELD = "lease_holder"

_LEASE_HOLDER_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,255}$")

INVALID_LEASE_HOLDER_MESSAGE = (
    "Invalid lease holder: expected 1 to 255 letters, digits, '.', '_', ':' or '-'."
)


class Lease(BaseModel):
    """Record that a holder uses a deployment until ``expires_at``.

    The holder names what uses the deployment, for example
    ``copilot:<session id>`` for a Copilot session or ``eval:<batch id>`` for
    an eval batch. The model service treats it as an opaque string.
    """

    model_config = ConfigDict(frozen=True)

    holder: str
    acquired_at: datetime
    expires_at: datetime


def is_valid_lease_holder(holder: Any) -> bool:
    """Return whether ``holder`` is a string the lease routes accept."""
    return isinstance(holder, str) and bool(_LEASE_HOLDER_PATTERN.match(holder))


def lease_ttl() -> timedelta:
    """Return how long a lease lasts after its last renewal."""
    return timedelta(milliseconds=config.COPILOT_LEASE_TTL_MS)


def is_lease_expired(lease: Lease, last_active_at: datetime, now: datetime) -> bool:
    """Return whether ``lease`` has expired.

    A lease expires only once the TTL has passed since both its last renewal
    and the deployment's last activity, so a deployment someone still chats
    with keeps its leases.

    Args:
        lease: The lease to check.
        last_active_at: When the leased deployment was last active.
        now: The current time.

    Returns:
        Whether the lease has expired.
    """
    return now >= lease.expires_at and now >= last_active_at + lease_ttl()
