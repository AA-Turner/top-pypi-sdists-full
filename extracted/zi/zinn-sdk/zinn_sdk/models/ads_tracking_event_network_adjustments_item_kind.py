from enum import StrEnum


class AdsTrackingEventNetworkAdjustmentsItemKind(StrEnum):
    RESTATEMENT = "restatement"
    RETRACTION = "retraction"

    def __str__(self) -> str:
        return str(self.value)
