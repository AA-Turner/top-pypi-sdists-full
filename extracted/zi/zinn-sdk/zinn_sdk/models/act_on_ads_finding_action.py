from enum import StrEnum


class ActOnAdsFindingAction(StrEnum):
    APPLY = "apply"
    DISMISS = "dismiss"

    def __str__(self) -> str:
        return str(self.value)
