from enum import StrEnum


class RenameCancelAcceptedStatus(StrEnum):
    CANCELLING = "cancelling"

    def __str__(self) -> str:
        return str(self.value)
