from enum import StrEnum


class AdsCrossBudgetNetworkReason(StrEnum):
    HELD = "held"
    NORETURN = "noReturn"
    OTHERCURRENCY = "otherCurrency"
    UNREADABLE = "unreadable"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
