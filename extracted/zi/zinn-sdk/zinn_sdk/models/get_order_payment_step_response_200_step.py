from enum import StrEnum


class GetOrderPaymentStepResponse200Step(StrEnum):
    CONFIRM = "confirm"
    PAY = "pay"
    SETTLING = "settling"

    def __str__(self) -> str:
        return str(self.value)
