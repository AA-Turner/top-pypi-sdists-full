from enum import StrEnum


class AdminPanelCardAudience(StrEnum):
    ALL = "all"
    PRODUCT_LINE = "product_line"

    def __str__(self) -> str:
        return str(self.value)
