from enum import StrEnum


class PluginAiCompleteInputRequestsItemMessagesItemRole(StrEnum):
    ASSISTANT = "assistant"
    USER = "user"

    def __str__(self) -> str:
        return str(self.value)
