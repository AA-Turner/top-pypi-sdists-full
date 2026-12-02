from enum import StrEnum


class PluginSupportTicketCreatedPriority(StrEnum):
    HIGH = "high"
    NORMAL = "normal"

    def __str__(self) -> str:
        return str(self.value)
