from enum import StrEnum


class AdsServerEventDeliveryPlatform(StrEnum):
    GOOGLE = "google"
    META = "meta"
    MICROSOFT = "microsoft"
    X = "x"

    def __str__(self) -> str:
        return str(self.value)
