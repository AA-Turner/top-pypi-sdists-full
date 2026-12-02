from enum import StrEnum


class AdminBoostHolderProduct(StrEnum):
    ACCOUNT = "account"
    PBN = "pbn"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
