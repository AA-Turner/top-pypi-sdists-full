from enum import StrEnum


class ComputeServerBillingMode(StrEnum):
    METERED = "metered"
    TERM = "term"

    def __str__(self) -> str:
        return str(self.value)
