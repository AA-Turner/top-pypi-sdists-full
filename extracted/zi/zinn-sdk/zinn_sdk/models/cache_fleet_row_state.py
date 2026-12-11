from enum import StrEnum


class CacheFleetRowState(StrEnum):
    NOT_REPORTED = "not_reported"
    OK = "ok"
    PROBLEM = "problem"

    def __str__(self) -> str:
        return str(self.value)
