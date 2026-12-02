from enum import StrEnum


class UploadAdsCrmCsvVendor(StrEnum):
    CALLS_CSV = "calls_csv"
    CSV = "csv"

    def __str__(self) -> str:
        return str(self.value)
