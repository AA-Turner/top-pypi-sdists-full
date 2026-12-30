# Python internals
from enum import StrEnum


class JobDeployOutcome(StrEnum):
    ARCHIVED = "archived"
    CREATED = "created"
    UNCHANGED = "unchanged"
    UPDATED = "updated"

    def __str__(self) -> str:
        return str(self.value)
