from enum import StrEnum


class PluginSiteConnectedScopesItem(StrEnum):
    SUPPORT_DIAGNOSTICS = "support.diagnostics"
    SUPPORT_TICKETS = "support.tickets"

    def __str__(self) -> str:
        return str(self.value)
