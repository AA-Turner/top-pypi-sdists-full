from enum import StrEnum


class AgedDomainPublicPageCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
