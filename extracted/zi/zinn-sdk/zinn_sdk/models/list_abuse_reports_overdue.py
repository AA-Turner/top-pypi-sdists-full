from enum import StrEnum


class ListAbuseReportsOverdue(StrEnum):
    TRUE = "true"

    def __str__(self) -> str:
        return str(self.value)
