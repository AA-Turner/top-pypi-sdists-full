from enum import StrEnum


class SeoOfferDomainResultsCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
