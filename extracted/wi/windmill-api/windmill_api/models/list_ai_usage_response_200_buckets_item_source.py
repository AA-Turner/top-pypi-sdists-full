from enum import Enum


class ListAiUsageResponse200BucketsItemSource(str, Enum):
    AGENT = "agent"
    CHAT = "chat"
    SCRIPT = "script"

    def __str__(self) -> str:
        return str(self.value)
