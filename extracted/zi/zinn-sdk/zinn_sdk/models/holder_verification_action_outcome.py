from enum import StrEnum


class HolderVerificationActionOutcome(StrEnum):
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
