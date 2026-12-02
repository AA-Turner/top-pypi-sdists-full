from enum import StrEnum


class GetAdminAnalyticsFunnelSliceBy(StrEnum):
    LOCALE = "locale"
    PRODUCT_LINE = "product_line"

    def __str__(self) -> str:
        return str(self.value)
