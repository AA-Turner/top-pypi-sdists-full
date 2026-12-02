from enum import StrEnum


class AdsOutcomeInSource(StrEnum):
    CRM = "crm"
    EVENTS = "events"
    PLUGIN = "plugin"
    STORE = "store"

    def __str__(self) -> str:
        return str(self.value)
