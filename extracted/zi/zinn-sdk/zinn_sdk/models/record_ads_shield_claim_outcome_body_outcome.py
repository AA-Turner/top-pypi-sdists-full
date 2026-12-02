from enum import StrEnum


class RecordAdsShieldClaimOutcomeBodyOutcome(StrEnum):
    CREDITED = "credited"
    DECLINED = "declined"

    def __str__(self) -> str:
        return str(self.value)
