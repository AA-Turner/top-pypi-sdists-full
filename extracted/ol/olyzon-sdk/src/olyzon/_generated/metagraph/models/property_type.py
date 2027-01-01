from enum import StrEnum


class PropertyType(StrEnum):
    BOOLEAN = "boolean"
    DATE = "date"
    MONEY = "money"
    NUMBER = "number"
    SELECT = "select"

    def __str__(self) -> str:
        return str(self.value)
