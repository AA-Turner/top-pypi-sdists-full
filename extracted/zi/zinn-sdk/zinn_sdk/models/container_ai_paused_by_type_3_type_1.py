from enum import StrEnum


class ContainerAiPausedByType3Type1(StrEnum):
    CREDIT = "credit"
    LIMIT = "limit"

    def __str__(self) -> str:
        return str(self.value)
