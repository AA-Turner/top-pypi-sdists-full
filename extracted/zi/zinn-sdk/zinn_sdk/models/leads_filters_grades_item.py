from enum import StrEnum


class LeadsFiltersGradesItem(StrEnum):
    ACTIVE = "active"
    LIVE = "live"
    UNVERIFIED = "unverified"

    def __str__(self) -> str:
        return str(self.value)
