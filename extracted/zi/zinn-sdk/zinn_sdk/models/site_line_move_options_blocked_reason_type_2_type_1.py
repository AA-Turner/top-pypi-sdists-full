from enum import StrEnum


class SiteLineMoveOptionsBlockedReasonType2Type1(StrEnum):
    MOVE_IN_PROGRESS = "move_in_progress"
    NEEDS_PLAN = "needs_plan"
    NOT_OFFERED = "not_offered"
    NOT_ON_FLEET = "not_on_fleet"
    NO_CAPACITY = "no_capacity"
    REGION_UNAVAILABLE = "region_unavailable"

    def __str__(self) -> str:
        return str(self.value)
