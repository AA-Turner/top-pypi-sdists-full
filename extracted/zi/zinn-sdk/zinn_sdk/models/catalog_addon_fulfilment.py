from enum import StrEnum


class CatalogAddonFulfilment(StrEnum):
    AUTOMATED = "automated"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
