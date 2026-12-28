from enum import StrEnum


class EmailMarketingSegmentRuleOp(StrEnum):
    CONTAINS = "contains"
    HAS = "has"
    HAS_NOT = "has_not"
    IN = "in"
    IS = "is"
    IS_NOT = "is_not"
    NOT_IN = "not_in"
    NOT_WITHIN = "not_within"
    WITHIN = "within"

    def __str__(self) -> str:
        return str(self.value)
