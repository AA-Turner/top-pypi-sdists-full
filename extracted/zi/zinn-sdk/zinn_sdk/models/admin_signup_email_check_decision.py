from enum import StrEnum


class AdminSignupEmailCheckDecision(StrEnum):
    ALLOWED = "allowed"
    REFUSED = "refused"
    REVIEW = "review"
    WARNED = "warned"

    def __str__(self) -> str:
        return str(self.value)
