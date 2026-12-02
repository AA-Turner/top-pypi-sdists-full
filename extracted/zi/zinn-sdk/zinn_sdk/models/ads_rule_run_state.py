from enum import StrEnum


class AdsRuleRunState(StrEnum):
    FAILED = "failed"
    OK = "ok"
    RUNNING = "running"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)
