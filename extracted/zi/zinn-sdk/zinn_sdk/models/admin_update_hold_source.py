from enum import StrEnum


class AdminUpdateHoldSource(StrEnum):
    AUTO = "auto"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
