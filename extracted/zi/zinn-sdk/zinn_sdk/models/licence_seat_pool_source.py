from enum import StrEnum


class LicenceSeatPoolSource(StrEnum):
    CLN = "cln"
    MANUAL = "manual"

    def __str__(self) -> str:
        return str(self.value)
