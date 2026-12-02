from enum import StrEnum


class AiSiteAgentLogSourceState(StrEnum):
    DENIED = "denied"
    OK = "ok"
    UNAVAILABLE = "unavailable"

    def __str__(self) -> str:
        return str(self.value)
