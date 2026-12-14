from enum import StrEnum


class PostLeadStoreShareLookupResponse200ResultsItemOutreachItemSource(StrEnum):
    HOUSE = "house"
    MAILED_EVENT = "mailed_event"
    OUTBOUND = "outbound"

    def __str__(self) -> str:
        return str(self.value)
