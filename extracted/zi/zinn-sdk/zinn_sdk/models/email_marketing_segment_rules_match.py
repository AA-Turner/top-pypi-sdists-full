from enum import StrEnum


class EmailMarketingSegmentRulesMatch(StrEnum):
    ALL = "all"
    ANY = "any"

    def __str__(self) -> str:
        return str(self.value)
