from enum import StrEnum


class WholesaleRateWriteScope(StrEnum):
    PLATFORM = "platform"
    PROGRAM = "program"
    PROGRAM_PLAN = "program_plan"
    PROGRAM_PRODUCT_LINE = "program_product_line"

    def __str__(self) -> str:
        return str(self.value)
