from enum import StrEnum


class SiteCdnSettingsUpdatePriceClass(StrEnum):
    ALL = "all"
    VALUE_0 = "100"
    VALUE_1 = "200"

    def __str__(self) -> str:
        return str(self.value)
