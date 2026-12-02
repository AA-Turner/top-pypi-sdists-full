from enum import StrEnum


class ListPbsKitsTier(StrEnum):
    FREE = "free"
    PRO = "pro"

    def __str__(self) -> str:
        return str(self.value)
