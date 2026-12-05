from enum import StrEnum


class LeadsDisputeListResponse200ResultsItemReason(StrEnum):
    BOUNCED = "bounced"
    WRONG = "wrong"

    def __str__(self) -> str:
        return str(self.value)
