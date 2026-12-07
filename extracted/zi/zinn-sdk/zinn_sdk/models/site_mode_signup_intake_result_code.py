from enum import StrEnum


class SiteModeSignupIntakeResultCode(StrEnum):
    BUSY = "busy"
    CLOSED = "closed"
    CONSENT = "consent"
    FULL = "full"
    INVALID = "invalid"
    SIGNATURE = "signature"

    def __str__(self) -> str:
        return str(self.value)
