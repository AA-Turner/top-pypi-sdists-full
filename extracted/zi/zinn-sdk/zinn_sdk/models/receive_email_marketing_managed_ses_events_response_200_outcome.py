from enum import StrEnum


class ReceiveEmailMarketingManagedSesEventsResponse200Outcome(StrEnum):
    APPLIED = "applied"
    DUPLICATE_OR_NONE = "duplicate_or_none"
    NO_TENANT_TAG = "no_tenant_tag"
    SUBSCRIBED = "subscribed"
    UNKNOWN_RECIPIENT = "unknown_recipient"
    UNREADABLE_EVENT = "unreadable_event"
    UNSUBSCRIBE_NOTED = "unsubscribe_noted"

    def __str__(self) -> str:
        return str(self.value)
