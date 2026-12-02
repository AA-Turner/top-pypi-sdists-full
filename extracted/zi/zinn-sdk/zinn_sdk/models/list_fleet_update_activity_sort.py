from enum import StrEnum


class ListFleetUpdateActivitySort(StrEnum):
    OUTCOME = "outcome"
    STARTED_AT = "started_at"
    VALUE_1 = "-started_at"
    VALUE_3 = "-outcome"

    def __str__(self) -> str:
        return str(self.value)
