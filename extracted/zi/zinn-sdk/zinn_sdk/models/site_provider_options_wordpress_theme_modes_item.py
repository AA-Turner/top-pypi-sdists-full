from enum import StrEnum


class SiteProviderOptionsWordpressThemeModesItem(StrEnum):
    CHOOSE = "choose"
    DEFAULT = "default"
    RANDOM = "random"

    def __str__(self) -> str:
        return str(self.value)
