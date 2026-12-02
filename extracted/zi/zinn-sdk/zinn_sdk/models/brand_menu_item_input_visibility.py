from enum import StrEnum


class BrandMenuItemInputVisibility(StrEnum):
    BOTH = "both"
    CLIENT = "client"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
