from enum import StrEnum


class FleetHostProvisionState(StrEnum):
    ACTIVE = "active"
    AWAITING_AGENT = "awaiting_agent"
    DECLARED = "declared"
    FAILED = "failed"
    PENDING = "pending"
    ROLLED_BACK = "rolled_back"

    def __str__(self) -> str:
        return str(self.value)
