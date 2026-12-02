from enum import StrEnum


class AdsPlanTrialEndReason(StrEnum):
    ENDED = "ended"
    SHARED_AD_ACCOUNT = "shared_ad_account"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
