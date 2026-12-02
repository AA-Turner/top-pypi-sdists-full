from enum import StrEnum


class AdsGrantRevokeOutcomeState(StrEnum):
    ALREADY_INVALID = "already_invalid"
    KEPT = "kept"
    RETRYING = "retrying"
    REVOKED = "revoked"

    def __str__(self) -> str:
        return str(self.value)
