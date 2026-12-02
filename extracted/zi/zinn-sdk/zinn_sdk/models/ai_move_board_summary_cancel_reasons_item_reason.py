from enum import StrEnum


class AiMoveBoardSummaryCancelReasonsItemReason(StrEnum):
    AUTO_CLEAR = "auto_clear"
    CUSTOMER = "customer"
    RESTARTED = "restarted"
    STAFF = "staff"
    SUPERSEDED = "superseded"
    UNRECORDED = "unrecorded"

    def __str__(self) -> str:
        return str(self.value)
