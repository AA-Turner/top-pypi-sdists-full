from enum import StrEnum


class LaunchFactsState(StrEnum):
    FAILED = "failed"
    READING = "reading"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
