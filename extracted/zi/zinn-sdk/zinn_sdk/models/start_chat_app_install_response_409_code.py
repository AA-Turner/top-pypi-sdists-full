from enum import StrEnum


class StartChatAppInstallResponse409Code(StrEnum):
    NOTCONFIGURED = "notConfigured"

    def __str__(self) -> str:
        return str(self.value)
