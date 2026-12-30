from enum import StrEnum


class StartChatAppInstallProvider(StrEnum):
    SLACK = "slack"

    def __str__(self) -> str:
        return str(self.value)
