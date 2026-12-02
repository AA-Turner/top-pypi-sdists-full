from enum import StrEnum


class ResellerServingChangeKind(StrEnum):
    SUSPEND = "suspend"
    UNSUSPEND = "unsuspend"

    def __str__(self) -> str:
        return str(self.value)
