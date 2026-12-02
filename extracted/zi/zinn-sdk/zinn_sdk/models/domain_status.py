from enum import StrEnum


class DomainStatus(StrEnum):
    ACTIVE = "active"
    CONNECTED = "connected"
    DELETED = "deleted"
    EXPIRED_GRACE = "expired_grace"
    EXPIRING = "expiring"
    PENDING_DELETE = "pending_delete"
    PENDING_REGISTRATION = "pending_registration"
    PENDING_TRANSFER_IN = "pending_transfer_in"
    REDEMPTION = "redemption"
    REGISTERING = "registering"
    REGISTRATION_FAILED = "registration_failed"
    SUSPENDED = "suspended"
    TRANSFERRED_OUT = "transferred_out"
    TRANSFERRING_IN = "transferring_in"
    TRANSFER_FAILED = "transfer_failed"

    def __str__(self) -> str:
        return str(self.value)
