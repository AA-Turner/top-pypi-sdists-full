from enum import StrEnum


class AdsGrantRevokeOutcomeReason(StrEnum):
    REVOKE = "revoke"
    SHARED = "shared"
    UNCONFIRMED = "unconfirmed"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
