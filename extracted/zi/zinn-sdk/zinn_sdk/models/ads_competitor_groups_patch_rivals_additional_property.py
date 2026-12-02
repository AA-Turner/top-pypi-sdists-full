from enum import StrEnum


class AdsCompetitorGroupsPatchRivalsAdditionalProperty(StrEnum):
    ADDED = "added"
    DISMISSED = "dismissed"

    def __str__(self) -> str:
        return str(self.value)
