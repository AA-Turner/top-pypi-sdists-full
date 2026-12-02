from enum import StrEnum


class AgencyBoardCardUpdateCoverColour(StrEnum):
    CRIT = "crit"
    INFO = "info"
    NEUTRAL = "neutral"
    OK = "ok"
    VALUE_6 = ""
    VIOLET = "violet"
    WARN = "warn"

    def __str__(self) -> str:
        return str(self.value)
