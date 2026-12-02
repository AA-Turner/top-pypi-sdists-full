from enum import StrEnum


class AdsWordPressConfigShieldRefusalType3Type1(StrEnum):
    CLICKSHIELDREQUIRED = "clickShieldRequired"
    NOTINGOODSTANDING = "notInGoodStanding"

    def __str__(self) -> str:
        return str(self.value)
