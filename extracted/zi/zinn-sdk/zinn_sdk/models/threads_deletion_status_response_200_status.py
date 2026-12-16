from enum import StrEnum


class ThreadsDeletionStatusResponse200Status(StrEnum):
    COMPLETED = "completed"

    def __str__(self) -> str:
        return str(self.value)
