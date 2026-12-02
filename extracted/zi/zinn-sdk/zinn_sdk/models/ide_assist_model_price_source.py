from enum import StrEnum


class IdeAssistModelPriceSource(StrEnum):
    ALIAS = "alias"
    MEASURED = "measured"
    OPERATOR = "operator"
    SHIPPED = "shipped"
    VENDOR = "vendor"

    def __str__(self) -> str:
        return str(self.value)
