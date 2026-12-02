from enum import StrEnum


class PbsLibraryAccountSessionKind(StrEnum):
    LICENCE = "licence"
    TEAM = "team"

    def __str__(self) -> str:
        return str(self.value)
