from enum import StrEnum


class MarketplaceFieldKind(StrEnum):
    BOOLEAN = "boolean"
    DATE = "date"
    DECIMAL = "decimal"
    DOMAIN = "domain"
    FILE = "file"
    INTEGER = "integer"
    MONEY = "money"
    MULTISELECT = "multiselect"
    SELECT = "select"
    TEXT = "text"
    TEXTAREA = "textarea"
    URL = "url"

    def __str__(self) -> str:
        return str(self.value)
