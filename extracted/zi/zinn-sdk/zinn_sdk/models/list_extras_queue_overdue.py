from enum import StrEnum


class ListExtrasQueueOverdue(StrEnum):
    TRUE = "true"

    def __str__(self) -> str:
        return str(self.value)
