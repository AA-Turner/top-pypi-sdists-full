from enum import StrEnum


class SiteFirewallXmlrpc(StrEnum):
    BLOCKED = "blocked"
    LIMITED = "limited"

    def __str__(self) -> str:
        return str(self.value)
