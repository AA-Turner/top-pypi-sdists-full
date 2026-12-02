from enum import StrEnum


class AdminSubscriptionGrantRequestKind(StrEnum):
    CREDIT = "credit"
    DAYS = "days"
    RESTORE_OWING = "restore_owing"

    def __str__(self) -> str:
        return str(self.value)
