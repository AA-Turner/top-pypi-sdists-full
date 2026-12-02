from enum import StrEnum


class AgentAppCode(StrEnum):
    ACTIVEPIECES = "activepieces"
    HERMES = "hermes"
    OPENCLAW = "openclaw"
    PAPERCLIP = "paperclip"

    def __str__(self) -> str:
        return str(self.value)
