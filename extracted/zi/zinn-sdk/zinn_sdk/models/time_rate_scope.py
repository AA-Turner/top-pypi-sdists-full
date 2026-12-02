from enum import StrEnum


class TimeRateScope(StrEnum):
    CLIENT = "client"
    ORG = "org"
    PROJECT = "project"
    TASK = "task"

    def __str__(self) -> str:
        return str(self.value)
