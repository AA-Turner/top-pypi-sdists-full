from enum import StrEnum


class AdsSocialAccountsItemLeversItemLever(StrEnum):
    AUDIENCES = "audiences"
    BUDGETS = "budgets"
    CREATIVES = "creatives"
    PLACEMENTS = "placements"

    def __str__(self) -> str:
        return str(self.value)
