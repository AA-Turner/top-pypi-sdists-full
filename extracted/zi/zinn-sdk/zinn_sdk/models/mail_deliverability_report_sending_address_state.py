from enum import StrEnum


class MailDeliverabilityReportSendingAddressState(StrEnum):
    CLEAN = "clean"
    LISTED = "listed"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
