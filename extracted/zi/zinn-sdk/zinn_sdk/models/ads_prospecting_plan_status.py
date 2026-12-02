from enum import StrEnum


class AdsProspectingPlanStatus(StrEnum):
    NOTHINGREADY = "nothingReady"
    PREVIEW = "preview"
    PROPOSED = "proposed"
    REFUSED = "refused"
    REJECTEDBEFORE = "rejectedBefore"

    def __str__(self) -> str:
        return str(self.value)
