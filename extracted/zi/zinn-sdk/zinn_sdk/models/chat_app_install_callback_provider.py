from enum import StrEnum


class ChatAppInstallCallbackProvider(StrEnum):
    SLACK = "slack"

    def __str__(self) -> str:
        return str(self.value)
