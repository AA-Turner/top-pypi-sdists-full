from enum import StrEnum


class HolderVerificationStaffNextStepsItemKind(StrEnum):
    CUSTOMER_REMINDER = "customer_reminder"
    DEADLINE = "deadline"
    PURGE = "purge"
    STAFF_ALERT = "staff_alert"

    def __str__(self) -> str:
        return str(self.value)
