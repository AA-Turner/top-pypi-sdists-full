from enum import StrEnum


class IncidentStepOutcome(StrEnum):
    DRY_RUN = "dry_run"
    FAILED = "failed"
    OK = "ok"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)
