from enum import StrEnum


class PreviewAdminGoogleAdsListKey(StrEnum):
    ACTIVE = "active"
    LAPSED = "lapsed"
    PAYING = "paying"

    def __str__(self) -> str:
        return str(self.value)
