from enum import StrEnum

class ActionsAllowanceAccountStatus(StrEnum):
    NOT_ALLOWED = "not_allowed"
    NO_ANSWER = "no_answer"
    OK = "ok"
    OLDER_BILLING = "older_billing"
    PERSONAL_ACCOUNT = "personal_account"
    PLAN_UNKNOWN = "plan_unknown"

    def __str__(self) -> str:
        return str(self.value)
