from enum import StrEnum


class WalletPursePurpose(StrEnum):
    AI = "ai"
    GENERAL = "general"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
