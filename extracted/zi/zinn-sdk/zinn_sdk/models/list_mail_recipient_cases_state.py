from enum import StrEnum


class ListMailRecipientCasesState(StrEnum):
    BLOCKED = "blocked"
    DISMISSED = "dismissed"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
