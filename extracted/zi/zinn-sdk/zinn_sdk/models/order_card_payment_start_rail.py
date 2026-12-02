from enum import StrEnum


class OrderCardPaymentStartRail(StrEnum):
    CARD = "card"

    def __str__(self) -> str:
        return str(self.value)
