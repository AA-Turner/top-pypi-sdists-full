from enum import StrEnum


class SiteFirewallUpdateLogin(StrEnum):
    STANDARD = "standard"
    STRICT = "strict"

    def __str__(self) -> str:
        return str(self.value)
