from enum import StrEnum


class AdminOutboundMailStatus(StrEnum):
    FAILING = "failing"
    PENDING = "pending"
    UNVERIFIED = "unverified"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
