from enum import StrEnum


class ClientWalletTopUpPurpose(StrEnum):
    AI = "ai"
    GENERAL = "general"

    def __str__(self) -> str:
        return str(self.value)
