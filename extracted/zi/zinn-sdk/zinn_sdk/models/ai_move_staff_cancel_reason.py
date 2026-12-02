from enum import StrEnum


class AiMoveStaffCancelReason(StrEnum):
    AUTO_CLEAR = "auto_clear"
    CUSTOMER = "customer"
    RESTARTED = "restarted"
    STAFF = "staff"
    SUPERSEDED = "superseded"
    UNRECORDED = "unrecorded"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
