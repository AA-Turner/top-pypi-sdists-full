from enum import StrEnum


class ListAdminComputeEligibilityState(StrEnum):
    ALL = "all"
    FLAGGED = "flagged"
    NOT_REQUESTED = "not_requested"
    PENDING = "pending"
    REJECTED = "rejected"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
