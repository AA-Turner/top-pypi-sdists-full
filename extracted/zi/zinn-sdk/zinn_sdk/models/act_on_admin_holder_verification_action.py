from enum import StrEnum


class ActOnAdminHolderVerificationAction(StrEnum):
    APPROVE = "approve"
    CLOSE = "close"
    CONFIRM = "confirm"
    LINKS = "links"
    REQUEST_CHANGES = "request-changes"

    def __str__(self) -> str:
        return str(self.value)
