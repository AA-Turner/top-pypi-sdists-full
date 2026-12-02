from enum import StrEnum


class ListSecurityOverviewFilter(StrEnum):
    ALL = "all"
    ATTENTION = "attention"
    INFECTED = "infected"

    def __str__(self) -> str:
        return str(self.value)
