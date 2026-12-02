from enum import StrEnum


class PluginSupportTicketInputKind(StrEnum):
    BUG = "bug"
    FEATURE_REQUEST = "feature_request"
    FEEDBACK = "feedback"
    HELP = "help"

    def __str__(self) -> str:
        return str(self.value)
