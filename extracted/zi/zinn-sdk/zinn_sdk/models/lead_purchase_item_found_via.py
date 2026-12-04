from enum import StrEnum


class LeadPurchaseItemFoundVia(StrEnum):
    SEARCH = "search"
    STORE = "store"

    def __str__(self) -> str:
        return str(self.value)
