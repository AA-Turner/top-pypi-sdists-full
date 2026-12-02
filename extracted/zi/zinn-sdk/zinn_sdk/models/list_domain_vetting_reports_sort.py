from enum import StrEnum


class ListDomainVettingReportsSort(StrEnum):
    DOMAIN = "domain"
    SCORE = "score"
    WORST = "worst"

    def __str__(self) -> str:
        return str(self.value)
