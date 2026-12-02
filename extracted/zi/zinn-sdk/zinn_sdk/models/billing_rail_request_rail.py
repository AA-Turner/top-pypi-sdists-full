from enum import StrEnum


class BillingRailRequestRail(StrEnum):
    ENGINE = "engine"
    PAYPAL = "paypal"

    def __str__(self) -> str:
        return str(self.value)
