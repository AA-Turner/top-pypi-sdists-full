from enum import StrEnum


class AdminListSiteMigrationsStatus(StrEnum):
    AUTHENTICATING = "authenticating"
    AWAITING_CUTOVER = "awaiting_cutover"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    FAILED = "failed"
    INVENTORYING = "inventorying"
    OPEN = "open"
    PENDING = "pending"
    STALLED = "stalled"
    TRANSFERRING = "transferring"
    VERIFYING = "verifying"

    def __str__(self) -> str:
        return str(self.value)
