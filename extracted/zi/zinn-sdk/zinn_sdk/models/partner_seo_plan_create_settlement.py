from enum import StrEnum


class PartnerSeoPlanCreateSettlement(StrEnum):
    PARTNER = "partner"

    def __str__(self) -> str:
        return str(self.value)
