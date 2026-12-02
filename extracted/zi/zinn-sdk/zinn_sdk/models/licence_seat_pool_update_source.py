from enum import StrEnum


class LicenceSeatPoolUpdateSource(StrEnum):
    CLN = "cln"
    MANUAL = "manual"

    def __str__(self) -> str:
        return str(self.value)
