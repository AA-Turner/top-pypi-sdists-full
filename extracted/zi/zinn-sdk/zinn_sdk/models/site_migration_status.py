from enum import StrEnum


class SiteMigrationStatus(StrEnum):
    AUTHENTICATING = "authenticating"
    AWAITING_CUTOVER = "awaiting_cutover"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    FAILED = "failed"
    INVENTORYING = "inventorying"
    PENDING = "pending"
    TRANSFERRING = "transferring"
    VERIFYING = "verifying"

    def __str__(self) -> str:
        return str(self.value)
