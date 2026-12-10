from enum import StrEnum


class PartnerDomainMailboxesMailboxesItemState(StrEnum):
    CREATED = "created"
    FAILED = "failed"
    LINK_SENT = "link_sent"
    REQUESTED = "requested"

    def __str__(self) -> str:
        return str(self.value)
