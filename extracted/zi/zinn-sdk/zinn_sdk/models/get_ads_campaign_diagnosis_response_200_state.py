from enum import StrEnum


class GetAdsCampaignDiagnosisResponse200State(StrEnum):
    HELD = "held"
    LIMITED = "limited"
    NEW = "new"
    NONE = "none"
    NOT_SHOWING = "not_showing"
    SHOWING = "showing"

    def __str__(self) -> str:
        return str(self.value)
