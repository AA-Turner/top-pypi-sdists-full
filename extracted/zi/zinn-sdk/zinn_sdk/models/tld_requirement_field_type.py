from enum import StrEnum


class TldRequirementFieldType(StrEnum):
    CHECK = "check"
    DATE = "date"
    SELECT = "select"
    TEXT = "text"

    def __str__(self) -> str:
        return str(self.value)
