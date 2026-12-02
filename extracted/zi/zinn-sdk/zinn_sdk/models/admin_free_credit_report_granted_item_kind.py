from enum import StrEnum


class AdminFreeCreditReportGrantedItemKind(StrEnum):
    GOODWILL = "goodwill"
    PROMO = "promo"
    SIGNUP = "signup"
    STAFF = "staff"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
