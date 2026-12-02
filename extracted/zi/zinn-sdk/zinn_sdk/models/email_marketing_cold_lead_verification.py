from enum import StrEnum


class EmailMarketingColdLeadVerification(StrEnum):
    CATCH_ALL = "catch_all"
    INVALID = "invalid"
    RISKY = "risky"
    UNCHECKED = "unchecked"
    VALID = "valid"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
