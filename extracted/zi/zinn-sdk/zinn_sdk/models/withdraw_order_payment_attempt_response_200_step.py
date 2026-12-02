from enum import StrEnum


class WithdrawOrderPaymentAttemptResponse200Step(StrEnum):
    CONFIRM = "confirm"
    PAY = "pay"
    SETTLING = "settling"

    def __str__(self) -> str:
        return str(self.value)
