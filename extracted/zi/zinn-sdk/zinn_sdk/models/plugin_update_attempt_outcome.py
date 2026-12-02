from enum import StrEnum


class PluginUpdateAttemptOutcome(StrEnum):
    FAILED = "failed"
    HELD = "held"
    ROLLED_BACK = "rolled_back"
    UNCHECKED = "unchecked"
    UPDATED = "updated"

    def __str__(self) -> str:
        return str(self.value)
