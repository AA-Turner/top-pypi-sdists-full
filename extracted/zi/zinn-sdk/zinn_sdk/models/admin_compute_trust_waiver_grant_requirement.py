from enum import StrEnum


class AdminComputeTrustWaiverGrantRequirement(StrEnum):
    CARD = "card"
    EMAIL = "email"

    def __str__(self) -> str:
        return str(self.value)
