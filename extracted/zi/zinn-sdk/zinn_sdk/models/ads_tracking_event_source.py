from enum import StrEnum


class AdsTrackingEventSource(StrEnum):
    CHECKOUT = "checkout"
    CRM = "crm"
    EVENTS = "events"
    LEDGER = "ledger"
    PLUGIN = "plugin"
    STORE = "store"

    def __str__(self) -> str:
        return str(self.value)
