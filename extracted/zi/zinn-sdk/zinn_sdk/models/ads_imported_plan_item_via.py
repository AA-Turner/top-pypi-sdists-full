from enum import StrEnum


class AdsImportedPlanItemVia(StrEnum):
    LADDER = "ladder"

    def __str__(self) -> str:
        return str(self.value)
