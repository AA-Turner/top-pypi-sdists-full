from enum import StrEnum


class WholesaleRateScope(StrEnum):
    PLATFORM = "platform"
    PLATFORM_PRODUCT_LINE = "platform_product_line"
    PROGRAM = "program"
    PROGRAM_PLAN = "program_plan"
    PROGRAM_PRODUCT_LINE = "program_product_line"

    def __str__(self) -> str:
        return str(self.value)
