from enum import StrEnum


class BulkSelector(StrEnum):
    FILTER = "filter"
    GROUP = "group"
    ORG = "org"
    PRODUCT_LINE = "product_line"
    SITES = "sites"

    def __str__(self) -> str:
        return str(self.value)
