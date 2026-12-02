from enum import StrEnum


class ComputeSetBackupTierRequestTier(StrEnum):
    PRO = "pro"
    STANDARD = "standard"

    def __str__(self) -> str:
        return str(self.value)
