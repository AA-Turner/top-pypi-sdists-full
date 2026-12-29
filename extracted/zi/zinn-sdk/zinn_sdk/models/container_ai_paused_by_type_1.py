from enum import StrEnum


class ContainerAiPausedByType1(StrEnum):
    CREDIT = "credit"
    LIMIT = "limit"

    def __str__(self) -> str:
        return str(self.value)
