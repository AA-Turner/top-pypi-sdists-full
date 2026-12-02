from enum import StrEnum


class ListCatalogPlansPriceFormat(StrEnum):
    MAP = "map"
    ROWS = "rows"

    def __str__(self) -> str:
        return str(self.value)
