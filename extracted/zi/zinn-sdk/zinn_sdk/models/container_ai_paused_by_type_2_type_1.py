from enum import StrEnum


class ContainerAiPausedByType2Type1(StrEnum):
    CREDIT = "credit"
    LIMIT = "limit"

    def __str__(self) -> str:
        return str(self.value)
