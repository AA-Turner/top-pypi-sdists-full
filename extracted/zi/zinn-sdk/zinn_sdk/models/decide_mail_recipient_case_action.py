from enum import StrEnum


class DecideMailRecipientCaseAction(StrEnum):
    BLOCK = "block"
    DISMISS = "dismiss"

    def __str__(self) -> str:
        return str(self.value)
