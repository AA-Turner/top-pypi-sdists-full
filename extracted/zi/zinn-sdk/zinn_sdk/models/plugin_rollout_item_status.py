from enum import StrEnum


class PluginRolloutItemStatus(StrEnum):
    FAILED = "failed"
    INSTALLED = "installed"
    PENDING = "pending"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
