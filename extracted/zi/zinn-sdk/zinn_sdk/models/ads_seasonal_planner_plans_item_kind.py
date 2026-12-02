from enum import StrEnum


class AdsSeasonalPlannerPlansItemKind(StrEnum):
    PEAK = "peak"
    QUIET = "quiet"

    def __str__(self) -> str:
        return str(self.value)
