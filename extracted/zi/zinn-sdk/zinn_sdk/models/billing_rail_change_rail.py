from enum import StrEnum


class BillingRailChangeRail(StrEnum):
    ENGINE = "engine"
    PAYPAL = "paypal"

    def __str__(self) -> str:
        return str(self.value)
