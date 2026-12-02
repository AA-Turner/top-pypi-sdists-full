from enum import StrEnum


class AdsShieldPlacementGuardItemSkipped(StrEnum):
    VALUE_0 = ""
    VENDORNOTGRANTED = "vendorNotGranted"

    def __str__(self) -> str:
        return str(self.value)
