from enum import StrEnum


class ListPublicGuestPostSitesSort(StrEnum):
    DR = "dr"
    NEWEST = "newest"
    PRICE = "price"

    def __str__(self) -> str:
        return str(self.value)
