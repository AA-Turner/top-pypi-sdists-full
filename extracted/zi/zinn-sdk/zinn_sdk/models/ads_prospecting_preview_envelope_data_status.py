from enum import StrEnum


class AdsProspectingPreviewEnvelopeDataStatus(StrEnum):
    BUILDING = "building"
    EXPIRED = "expired"
    FAILED = "failed"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
