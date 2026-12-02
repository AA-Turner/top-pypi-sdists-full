from enum import StrEnum


class MailDeliverabilityReportAdviceItem(StrEnum):
    ADDRESS_LISTED = "address_listed"
    ALL_CLEAR = "all_clear"
    DOMAIN_AT_LIMIT = "domain_at_limit"
    FAILING_FROM_US = "failing_from_us"
    MAILBOX_AT_LIMIT = "mailbox_at_limit"
    MAILBOX_SUSPENDED = "mailbox_suspended"
    NO_REPORTS = "no_reports"
    UNALIGNED_SERVICE = "unaligned_service"

    def __str__(self) -> str:
        return str(self.value)
