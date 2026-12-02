from enum import StrEnum


class EmailMarketingSenderHealthStatus(StrEnum):
    BLIND = "blind"
    FAIL = "fail"
    OK = "ok"
    WARN = "warn"

    def __str__(self) -> str:
        return str(self.value)
