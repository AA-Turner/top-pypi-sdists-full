from enum import StrEnum


class ListAiModelsStatus(StrEnum):
    ALL = "all"

    def __str__(self) -> str:
        return str(self.value)
