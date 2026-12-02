from enum import StrEnum


class AdsBudgetFlagQualitySignal(StrEnum):
    ACTIVATION = "activation"
    PAID = "paid"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
