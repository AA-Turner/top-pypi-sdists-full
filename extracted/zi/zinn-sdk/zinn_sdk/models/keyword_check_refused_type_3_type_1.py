from enum import StrEnum


class KeywordCheckRefusedType3Type1(StrEnum):
    DAILY_CAP = "daily_cap"
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    SUPPLIER_UNAVAILABLE = "supplier_unavailable"

    def __str__(self) -> str:
        return str(self.value)
