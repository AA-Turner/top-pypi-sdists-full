from enum import StrEnum


class MigrationDiscoveryResultOutcome(StrEnum):
    IDENTIFIED = "identified"
    PENDING = "pending"
    UNIDENTIFIED = "unidentified"
    UNREACHABLE = "unreachable"

    def __str__(self) -> str:
        return str(self.value)
