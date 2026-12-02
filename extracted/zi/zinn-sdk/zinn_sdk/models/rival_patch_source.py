from enum import StrEnum


class RivalPatchSource(StrEnum):
    VENDOR_PAGE = "vendor_page"
    WPORG = "wporg"

    def __str__(self) -> str:
        return str(self.value)
