from enum import StrEnum


class OutboundMailAccountStatus(StrEnum):
    FAILING = "failing"
    PENDING = "pending"
    UNVERIFIED = "unverified"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
