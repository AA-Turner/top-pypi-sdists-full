from enum import StrEnum


class AdsServerEventNetworkPlatform(StrEnum):
    GOOGLE = "google"
    META = "meta"
    MICROSOFT = "microsoft"
    X = "x"

    def __str__(self) -> str:
        return str(self.value)
