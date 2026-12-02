from enum import StrEnum


class AdsSocialAccountsItemReviewType0FindingsItemLever(StrEnum):
    AUDIENCES = "audiences"
    CREATIVES = "creatives"

    def __str__(self) -> str:
        return str(self.value)
