from enum import StrEnum


class EmailMarketingColdWarmupState(StrEnum):
    OFF = "off"
    PAUSED = "paused"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
