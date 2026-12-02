from enum import StrEnum


class AdminTicketPluginLicenceStatus(StrEnum):
    MISMATCH = "mismatch"
    NOT_CLAIMED = "not_claimed"
    UNVERIFIED = "unverified"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
