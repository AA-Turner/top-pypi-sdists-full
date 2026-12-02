from enum import StrEnum


class MoveSiteForStorageBodyPackCode(StrEnum):
    EXTRA_STORAGE_100GB = "extra_storage_100gb"
    EXTRA_STORAGE_10GB = "extra_storage_10gb"
    EXTRA_STORAGE_50GB = "extra_storage_50gb"

    def __str__(self) -> str:
        return str(self.value)
