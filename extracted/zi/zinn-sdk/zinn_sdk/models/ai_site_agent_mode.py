from enum import StrEnum


class AiSiteAgentMode(StrEnum):
    ASK = "ask"
    AUTO = "auto"
    CANARY = "canary"

    def __str__(self) -> str:
        return str(self.value)
