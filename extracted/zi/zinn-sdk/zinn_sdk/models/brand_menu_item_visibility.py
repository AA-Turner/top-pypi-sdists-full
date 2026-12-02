from enum import StrEnum


class BrandMenuItemVisibility(StrEnum):
    BOTH = "both"
    CLIENT = "client"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
