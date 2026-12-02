from enum import StrEnum


class AdsCampaignDiagnosisReasonsItem(StrEnum):
    BUDGET = "budget"
    HELD = "held"
    LEARNING = "learning"
    LOW_VOLUME = "low_volume"
    NEW = "new"
    NOT_ELIGIBLE = "not_eligible"
    NO_AUCTIONS = "no_auctions"
    POLICY = "policy"
    RANK = "rank"

    def __str__(self) -> str:
        return str(self.value)
