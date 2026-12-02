from enum import StrEnum


class ChatSettingsDocumentFormat(StrEnum):
    ZINN_CHAT_SETTINGS = "zinn-chat-settings"

    def __str__(self) -> str:
        return str(self.value)
