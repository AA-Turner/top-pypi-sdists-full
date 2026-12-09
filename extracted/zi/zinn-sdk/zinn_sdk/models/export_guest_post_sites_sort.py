from enum import StrEnum


class ExportGuestPostSitesSort(StrEnum):
    DR = "dr"
    NEWEST = "newest"
    PRICE = "price"

    def __str__(self) -> str:
        return str(self.value)
