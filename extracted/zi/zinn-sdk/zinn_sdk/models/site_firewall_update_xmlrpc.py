from enum import StrEnum


class SiteFirewallUpdateXmlrpc(StrEnum):
    BLOCKED = "blocked"
    LIMITED = "limited"

    def __str__(self) -> str:
        return str(self.value)
