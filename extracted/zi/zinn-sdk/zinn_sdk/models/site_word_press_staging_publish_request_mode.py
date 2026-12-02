from enum import StrEnum


class SiteWordPressStagingPublishRequestMode(StrEnum):
    BOTH = "both"
    DB = "db"
    FILES = "files"

    def __str__(self) -> str:
        return str(self.value)
