from enum import StrEnum


class AdsShieldPlacementGuardItemPlatform(StrEnum):
    GOOGLE = "google"
    META = "meta"
    MICROSOFT = "microsoft"

    def __str__(self) -> str:
        return str(self.value)
