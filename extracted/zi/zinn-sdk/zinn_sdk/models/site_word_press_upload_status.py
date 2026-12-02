from enum import StrEnum


class SiteWordPressUploadStatus(StrEnum):
    ASSEMBLING = "assembling"
    FAILED = "failed"
    INSTALLED = "installed"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
