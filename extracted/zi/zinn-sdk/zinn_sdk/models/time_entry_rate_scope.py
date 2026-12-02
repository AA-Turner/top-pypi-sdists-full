from enum import StrEnum


class TimeEntryRateScope(StrEnum):
    CLIENT = "client"
    ORG = "org"
    PROJECT = "project"
    TASK = "task"

    def __str__(self) -> str:
        return str(self.value)
