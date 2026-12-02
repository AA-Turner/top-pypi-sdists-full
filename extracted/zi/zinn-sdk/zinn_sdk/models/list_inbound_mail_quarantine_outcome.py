from enum import StrEnum


class ListInboundMailQuarantineOutcome(StrEnum):
    DUPLICATE = "duplicate"
    FAILED = "failed"
    FILED = "filed"
    FOREIGN = "foreign"
    RESOLVED_BY_STAFF = "resolved_by_staff"
    UNROUTABLE = "unroutable"

    def __str__(self) -> str:
        return str(self.value)
