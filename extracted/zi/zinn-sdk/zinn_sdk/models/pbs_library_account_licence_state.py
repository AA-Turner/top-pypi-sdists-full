from enum import StrEnum


class PbsLibraryAccountLicenceState(StrEnum):
    ACTIVE = "active"
    LAPSED = "lapsed"

    def __str__(self) -> str:
        return str(self.value)
