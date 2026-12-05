from enum import StrEnum


class LeadsDisputeCreateBodyReason(StrEnum):
    BOUNCED = "bounced"
    WRONG = "wrong"

    def __str__(self) -> str:
        return str(self.value)
