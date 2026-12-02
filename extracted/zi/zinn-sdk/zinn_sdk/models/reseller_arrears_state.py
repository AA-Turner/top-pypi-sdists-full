from enum import StrEnum


class ResellerArrearsState(StrEnum):
    REMINDING = "reminding"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
