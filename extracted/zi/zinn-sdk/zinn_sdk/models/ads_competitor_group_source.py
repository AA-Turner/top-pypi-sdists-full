from enum import StrEnum


class AdsCompetitorGroupSource(StrEnum):
    COPIED = "copied"
    TRANSLATED = "translated"
    WRITTEN = "written"

    def __str__(self) -> str:
        return str(self.value)
