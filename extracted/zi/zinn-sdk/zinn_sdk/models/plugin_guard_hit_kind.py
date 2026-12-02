from enum import StrEnum


class PluginGuardHitKind(StrEnum):
    BLOCKLIST = "blocklist"
    PHISHING = "phishing"

    def __str__(self) -> str:
        return str(self.value)
