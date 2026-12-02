from enum import StrEnum


class BoardAutomationConditionOp(StrEnum):
    CONTAINS = "contains"
    EQ = "eq"
    GT = "gt"
    IN = "in"
    IS_NOT_SET = "is_not_set"
    IS_SET = "is_set"
    LT = "lt"
    MATCHES = "matches"
    NE = "ne"
    NOT_CONTAINS = "not_contains"
    NOT_IN = "not_in"

    def __str__(self) -> str:
        return str(self.value)
