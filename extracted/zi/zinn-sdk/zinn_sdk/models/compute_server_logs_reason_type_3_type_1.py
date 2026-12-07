from enum import StrEnum


class ComputeServerLogsReasonType3Type1(StrEnum):
    LOG_NOT_PRESENT = "log_not_present"
    LOG_UNREADABLE = "log_unreadable"
    NOT_MANAGED = "not_managed"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
