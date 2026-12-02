from enum import StrEnum


class ResellerTaxRegistrationRemovalEnvelopeDataOutcome(StrEnum):
    DELETED = "deleted"
    ENDED = "ended"

    def __str__(self) -> str:
        return str(self.value)
