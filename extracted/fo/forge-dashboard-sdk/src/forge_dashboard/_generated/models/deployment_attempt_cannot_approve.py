from enum import StrEnum

class DeploymentAttemptCannotApprove(StrEnum):
    MISSING_PERMISSION = "missing_permission"
    NOT_REVIEWER = "not_reviewer"
    NO_LINKED_ACCOUNT = "no_linked_account"

    def __str__(self) -> str:
        return str(self.value)
