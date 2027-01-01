from enum import StrEnum

class MergeFactsState(StrEnum):
    CHECKING = "checking"
    UNKNOWN = "unknown"
    VALUE_0 = ""
    WAITING_FOR_CI = "waiting_for_ci"

    def __str__(self) -> str:
        return str(self.value)
