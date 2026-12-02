from enum import StrEnum


class AdsProspectingPlanGroupsItemStatus(StrEnum):
    READY = "ready"
    SKIPPED = "skipped"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
