from enum import StrEnum


class MigrationProbeStateStatus(StrEnum):
    DONE = "done"
    PENDING = "pending"
    REFUSED = "refused"

    def __str__(self) -> str:
        return str(self.value)
