from enum import StrEnum


class DisputePartnerSeoAutopilotOrderBodyReasonCode(StrEnum):
    LINK_REMOVED = "link_removed"
    NOT_AS_DESCRIBED = "not_as_described"
    NOT_DELIVERED = "not_delivered"
    OTHER = "other"

    def __str__(self) -> str:
        return str(self.value)
