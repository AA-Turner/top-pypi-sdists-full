from enum import StrEnum


class AgedDomainOrderWarningCode(StrEnum):
    ANOTHER_OPEN_ORDER = "another_open_order"
    OTHER = "other"
    PRICE_ROSE = "price_rose"
    UNCONFIRMED = "unconfirmed"

    def __str__(self) -> str:
        return str(self.value)
