from enum import StrEnum


class AdsAuditRunSummaryWasteOffer(StrEnum):
    BLIND = "blind"
    CHECKED = "checked"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)
