from enum import Enum


class ListAiUsageSource(str, Enum):
    AGENT = "agent"
    CHAT = "chat"

    def __str__(self) -> str:
        return str(self.value)
