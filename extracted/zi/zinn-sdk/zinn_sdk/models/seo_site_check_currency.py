from enum import StrEnum


class SeoSiteCheckCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
