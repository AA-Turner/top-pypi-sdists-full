from enum import StrEnum


class LeadsDisputeCreateResponse200Status(StrEnum):
    CREDITED = "credited"
    DECLINED = "declined"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
