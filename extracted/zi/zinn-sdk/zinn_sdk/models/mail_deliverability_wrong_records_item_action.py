from enum import StrEnum


class MailDeliverabilityWrongRecordsItemAction(StrEnum):
    CHANGE = "change"
    REMOVE = "remove"

    def __str__(self) -> str:
        return str(self.value)
