from enum import StrEnum


class BoxIncidentEventsItemOutcome(StrEnum):
    DRY_RUN = "dry_run"
    FAILED = "failed"
    OK = "ok"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)
