from enum import StrEnum


class ComputeEligibilityState(StrEnum):
    NOT_REQUESTED = "not_requested"
    PENDING = "pending"
    REJECTED = "rejected"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
