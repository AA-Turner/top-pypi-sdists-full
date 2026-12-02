from enum import StrEnum


class SignupLinkStateState(StrEnum):
    EXISTS = "exists"
    EXPIRED = "expired"
    INVALID = "invalid"
    USED = "used"
    VALID = "valid"

    def __str__(self) -> str:
        return str(self.value)
