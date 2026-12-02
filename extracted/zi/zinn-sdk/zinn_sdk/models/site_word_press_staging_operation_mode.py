from enum import StrEnum


class SiteWordPressStagingOperationMode(StrEnum):
    BOTH = "both"
    DB = "db"
    FILES = "files"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
