from enum import StrEnum


class LeadsDisputeCreateResponse201Reason(StrEnum):
    BOUNCED = "bounced"
    WRONG = "wrong"

    def __str__(self) -> str:
        return str(self.value)
