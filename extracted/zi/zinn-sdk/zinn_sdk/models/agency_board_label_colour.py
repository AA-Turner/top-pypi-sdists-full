from enum import StrEnum


class AgencyBoardLabelColour(StrEnum):
    CRIT = "crit"
    INFO = "info"
    NEUTRAL = "neutral"
    OK = "ok"
    VIOLET = "violet"
    WARN = "warn"

    def __str__(self) -> str:
        return str(self.value)
