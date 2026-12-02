from enum import StrEnum


class AdminOfferWriteAudience(StrEnum):
    EVERYONE = "everyone"
    NON_RESELLERS = "non_resellers"
    RESELLERS = "resellers"

    def __str__(self) -> str:
        return str(self.value)
