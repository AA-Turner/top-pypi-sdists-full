# Python internals
from enum import StrEnum


class ListJobRunsSortType0Item(StrEnum):
    ATTEMPT = "attempt"
    CREATED_AT = "created_at"
    DURATION_SECONDS = "duration_seconds"
    FINISHED_AT = "finished_at"
    NUMBER = "number"
    STARTED_AT = "started_at"

    def __str__(self) -> str:
        return str(self.value)
