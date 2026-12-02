from enum import StrEnum


class ExportAdminGoogleAdsListKey(StrEnum):
    ACTIVE = "active"
    LAPSED = "lapsed"
    PAYING = "paying"

    def __str__(self) -> str:
        return str(self.value)
