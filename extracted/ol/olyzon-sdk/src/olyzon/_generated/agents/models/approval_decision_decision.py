from enum import StrEnum


class ApprovalDecisionDecision(StrEnum):
    ALWAYS = "always"
    ONCE = "once"
    REFUSE = "refuse"

    def __str__(self) -> str:
        return str(self.value)
