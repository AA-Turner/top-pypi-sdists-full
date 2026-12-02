from enum import StrEnum


class AdsShieldPlacementGuardItemBasis(StrEnum):
    FIRST_PARTY = "first_party"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
