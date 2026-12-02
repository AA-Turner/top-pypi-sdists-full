from enum import StrEnum


class BoardAutomationOutcome(StrEnum):
    ALREADY_FIRED = "already_fired"
    CHAIN_DEPTH_EXCEEDED = "chain_depth_exceeded"
    CONDITIONS_FAILED = "conditions_failed"
    FAILED = "failed"
    FIRED = "fired"
    PARTIAL = "partial"
    RATE_LIMITED = "rate_limited"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)
