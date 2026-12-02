from enum import StrEnum


class AdsCampaignDiagnosisState(StrEnum):
    HELD = "held"
    LIMITED = "limited"
    NEW = "new"
    NOT_SHOWING = "not_showing"
    SHOWING = "showing"

    def __str__(self) -> str:
        return str(self.value)
