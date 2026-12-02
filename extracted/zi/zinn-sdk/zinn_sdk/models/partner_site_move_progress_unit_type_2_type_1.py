from enum import StrEnum


class PartnerSiteMoveProgressUnitType2Type1(StrEnum):
    BYTES = "bytes"
    FILES = "files"
    MB_FREE = "mb_free"

    def __str__(self) -> str:
        return str(self.value)
