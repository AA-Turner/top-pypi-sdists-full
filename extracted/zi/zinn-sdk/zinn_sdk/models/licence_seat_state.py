from enum import StrEnum


class LicenceSeatState(StrEnum):
    ASSIGNED = "assigned"
    FREE = "free"
    RELEASING = "releasing"
    RETIRED = "retired"

    def __str__(self) -> str:
        return str(self.value)
