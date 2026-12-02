from enum import StrEnum


class SiteFormResultReason(StrEnum):
    EMAIL = "email"
    INVALID = "invalid"
    NOT_ENABLED = "not_enabled"
    ORIGIN = "origin"
    RATE = "rate"
    RECIPIENT = "recipient"
    UNAVAILABLE = "unavailable"
    VERIFICATION = "verification"

    def __str__(self) -> str:
        return str(self.value)
