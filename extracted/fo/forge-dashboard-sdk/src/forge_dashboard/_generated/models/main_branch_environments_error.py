from enum import StrEnum

class MainBranchEnvironmentsError(StrEnum):
    FORBIDDEN = "forbidden"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
