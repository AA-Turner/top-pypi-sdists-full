from enum import StrEnum


class LeadsPurchaseCreateKind(StrEnum):
    LIVEFIND = "livefind"
    STORED = "stored"

    def __str__(self) -> str:
        return str(self.value)
