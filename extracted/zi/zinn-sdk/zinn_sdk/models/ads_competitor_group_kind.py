from enum import StrEnum


class AdsCompetitorGroupKind(StrEnum):
    BLOCK = "block"
    GROUP = "group"

    def __str__(self) -> str:
        return str(self.value)
