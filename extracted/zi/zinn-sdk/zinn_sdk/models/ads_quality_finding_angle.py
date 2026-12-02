from enum import StrEnum


class AdsQualityFindingAngle(StrEnum):
    DISCOUNT = "discount"
    FREE = "free"
    MONEYBACK = "moneyBack"
    NOCARD = "noCard"
    NOCONTRACT = "noContract"
    PRICE = "price"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
