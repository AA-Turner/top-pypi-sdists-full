from enum import StrEnum


class SiteFirewallLogin(StrEnum):
    STANDARD = "standard"
    STRICT = "strict"

    def __str__(self) -> str:
        return str(self.value)
