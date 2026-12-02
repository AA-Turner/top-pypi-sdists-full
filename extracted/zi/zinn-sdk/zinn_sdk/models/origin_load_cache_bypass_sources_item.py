from enum import StrEnum


class OriginLoadCacheBypassSourcesItem(StrEnum):
    CURRENCY = "currency"
    DOWNLOAD_MANAGER = "download_manager"
    GEOLOCATION = "geolocation"
    OTHER = "other"
    SESSION = "session"

    def __str__(self) -> str:
        return str(self.value)
