from enum import StrEnum


class TimeRateCreateScope(StrEnum):
    CLIENT = "client"
    ORG = "org"
    PROJECT = "project"
    TASK = "task"

    def __str__(self) -> str:
        return str(self.value)
