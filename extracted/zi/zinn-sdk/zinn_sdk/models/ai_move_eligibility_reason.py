from enum import StrEnum


class AiMoveEligibilityReason(StrEnum):
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    NOT_OFFERED = "not_offered"
    NO_PLAN = "no_plan"
    TRIAL = "trial"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
