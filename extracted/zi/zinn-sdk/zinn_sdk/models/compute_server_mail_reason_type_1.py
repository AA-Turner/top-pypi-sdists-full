from enum import StrEnum


class ComputeServerMailReasonType1(StrEnum):
    NOT_MANAGED = "not_managed"

    def __str__(self) -> str:
        return str(self.value)
