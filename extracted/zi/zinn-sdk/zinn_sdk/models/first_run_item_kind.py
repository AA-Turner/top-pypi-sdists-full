from enum import StrEnum


class FirstRunItemKind(StrEnum):
    FEATURE = "feature"
    READY = "ready"
    SERVICE = "service"
    SITE = "site"
    SITE_ADDON = "site_addon"

    def __str__(self) -> str:
        return str(self.value)
