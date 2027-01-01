from enum import StrEnum

class ActionsAllowanceAccountPlanReason(StrEnum):
    NOT_ALLOWED = "not_allowed"
    NO_ANSWER = "no_answer"
    UNRECOGNIZED = "unrecognized"

    def __str__(self) -> str:
        return str(self.value)
