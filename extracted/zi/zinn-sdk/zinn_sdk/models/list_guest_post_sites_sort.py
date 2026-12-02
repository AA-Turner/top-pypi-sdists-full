from enum import StrEnum


class ListGuestPostSitesSort(StrEnum):
    DR = "dr"
    NEWEST = "newest"
    PRICE = "price"

    def __str__(self) -> str:
        return str(self.value)
