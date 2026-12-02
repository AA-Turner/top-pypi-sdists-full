from enum import StrEnum


class AdsRuleScheduleState(StrEnum):
    ERROR = "error"
    OK = "ok"
    PAUSED = "paused"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
