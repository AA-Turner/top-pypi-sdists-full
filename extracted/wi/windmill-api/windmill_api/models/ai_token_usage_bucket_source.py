from enum import Enum


class AITokenUsageBucketSource(str, Enum):
    AGENT = "agent"
    CHAT = "chat"

    def __str__(self) -> str:
        return str(self.value)
