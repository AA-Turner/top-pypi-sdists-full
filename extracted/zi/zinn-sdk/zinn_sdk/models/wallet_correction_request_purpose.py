from enum import StrEnum


class WalletCorrectionRequestPurpose(StrEnum):
    GENERAL = "general"

    def __str__(self) -> str:
        return str(self.value)
