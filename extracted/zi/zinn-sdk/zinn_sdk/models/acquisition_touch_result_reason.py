from enum import StrEnum


class AcquisitionTouchResultReason(StrEnum):
    EMPTY = "empty"
    IMPERSONATION = "impersonation"
    LATE = "late"
    NOT_OWNER = "not_owner"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
