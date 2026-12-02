from enum import StrEnum


class RetractAdsOutcomesBodyRetractionsItemKind(StrEnum):
    ACTIVATION = "activation"
    FREE_LISTING = "free_listing"
    LEAD = "lead"
    PURCHASE = "purchase"
    RENEWAL = "renewal"
    SIGNUP = "signup"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
