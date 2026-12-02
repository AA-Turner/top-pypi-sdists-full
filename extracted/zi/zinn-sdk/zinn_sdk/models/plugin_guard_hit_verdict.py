from enum import StrEnum


class PluginGuardHitVerdict(StrEnum):
    BLOCKED = "blocked"
    KIT = "kit"
    SUSPECT = "suspect"

    def __str__(self) -> str:
        return str(self.value)
