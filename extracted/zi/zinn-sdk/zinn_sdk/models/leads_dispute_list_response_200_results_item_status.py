from enum import StrEnum


class LeadsDisputeListResponse200ResultsItemStatus(StrEnum):
    CREDITED = "credited"
    DECLINED = "declined"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
