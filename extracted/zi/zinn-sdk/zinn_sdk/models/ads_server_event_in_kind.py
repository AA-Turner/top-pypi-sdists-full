from enum import StrEnum


class AdsServerEventInKind(StrEnum):
    ACTIVATION = "activation"
    FREE_LISTING = "free_listing"
    LEAD = "lead"
    PURCHASE = "purchase"
    RETAINED30 = "retained30"
    RETAINED7 = "retained7"
    SIGNUP = "signup"
    TRIAL = "trial"
    UPGRADE = "upgrade"

    def __str__(self) -> str:
        return str(self.value)
