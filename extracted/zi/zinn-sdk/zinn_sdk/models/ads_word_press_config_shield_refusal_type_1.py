from enum import StrEnum


class AdsWordPressConfigShieldRefusalType1(StrEnum):
    CLICKSHIELDREQUIRED = "clickShieldRequired"
    NOTINGOODSTANDING = "notInGoodStanding"

    def __str__(self) -> str:
        return str(self.value)
