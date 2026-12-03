from enum import StrEnum


class PromotionItemTrialState(StrEnum):
    ANY = "any"
    NOT_ON_TRIAL = "not_on_trial"
    ON_TRIAL = "on_trial"

    def __str__(self) -> str:
        return str(self.value)
