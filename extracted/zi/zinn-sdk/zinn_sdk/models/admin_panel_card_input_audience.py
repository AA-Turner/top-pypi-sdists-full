from enum import StrEnum


class AdminPanelCardInputAudience(StrEnum):
    ALL = "all"
    PRODUCT_LINE = "product_line"

    def __str__(self) -> str:
        return str(self.value)
