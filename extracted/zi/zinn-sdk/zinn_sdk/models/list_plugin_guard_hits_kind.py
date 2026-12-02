from enum import StrEnum


class ListPluginGuardHitsKind(StrEnum):
    BLOCKLIST = "blocklist"
    PHISHING = "phishing"

    def __str__(self) -> str:
        return str(self.value)
