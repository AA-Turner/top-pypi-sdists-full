from enum import StrEnum


class RivalSource(StrEnum):
    VENDOR_PAGE = "vendor_page"
    WPORG = "wporg"

    def __str__(self) -> str:
        return str(self.value)
