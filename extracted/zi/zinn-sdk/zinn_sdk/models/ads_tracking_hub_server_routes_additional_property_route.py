from enum import StrEnum


class AdsTrackingHubServerRoutesAdditionalPropertyRoute(StrEnum):
    CONNECTED = "connected"
    KEY = "key"
    NONE = "none"
    STORED = "stored"

    def __str__(self) -> str:
        return str(self.value)
