from enum import StrEnum


class ResellerLineDiscountScope(StrEnum):
    PLATFORM = "platform"
    PLATFORM_PRODUCT_LINE = "platform_product_line"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)
