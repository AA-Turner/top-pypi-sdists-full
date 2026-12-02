from enum import StrEnum


class BulkSiteImportPreviewFileErrorType2Type1(StrEnum):
    FILE_EMPTY = "file_empty"
    FILE_TOO_LARGE = "file_too_large"
    NO_ROWS = "no_rows"

    def __str__(self) -> str:
        return str(self.value)
