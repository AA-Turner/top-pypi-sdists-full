from enum import StrEnum


class AdsShieldExclusionJunkClass(StrEnum):
    KIDS = "kids"
    MFA = "mfa"
    MOBILE_APP = "mobile_app"
    PARKED = "parked"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
