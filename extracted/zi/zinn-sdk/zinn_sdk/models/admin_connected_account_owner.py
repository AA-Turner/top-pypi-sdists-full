from enum import StrEnum


class AdminConnectedAccountOwner(StrEnum):
    ORG = "org"
    PLATFORM = "platform"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
