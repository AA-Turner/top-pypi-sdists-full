from enum import StrEnum


class AdsSeasonalPlannerPlansItemState(StrEnum):
    ACTIVE = "active"
    DISMISSED = "dismissed"
    DONE = "done"
    EXPIRED = "expired"
    PROPOSED = "proposed"
    RESTORING = "restoring"

    def __str__(self) -> str:
        return str(self.value)
