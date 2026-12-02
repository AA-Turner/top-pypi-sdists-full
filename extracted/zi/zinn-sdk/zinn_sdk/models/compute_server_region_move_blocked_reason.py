from enum import StrEnum


class ComputeServerRegionMoveBlockedReason(StrEnum):
    NOT_ACTIVE = "not_active"
    NO_OTHER_CITY = "no_other_city"
    OPENS_AFTER_SITE_MOVES = "opens_after_site_moves"
    SUPPLIER_CANNOT_CARRY = "supplier_cannot_carry"

    def __str__(self) -> str:
        return str(self.value)
