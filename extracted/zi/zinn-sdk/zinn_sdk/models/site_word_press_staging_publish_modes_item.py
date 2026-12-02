from enum import StrEnum


class SiteWordPressStagingPublishModesItem(StrEnum):
    BOTH = "both"
    DB = "db"
    FILES = "files"

    def __str__(self) -> str:
        return str(self.value)
