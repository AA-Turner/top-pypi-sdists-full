from enum import StrEnum


class SeoTargetToolCatalogueCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
