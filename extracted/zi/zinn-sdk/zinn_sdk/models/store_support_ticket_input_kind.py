from enum import StrEnum


class StoreSupportTicketInputKind(StrEnum):
    BUG = "bug"
    FEATURE_REQUEST = "feature_request"
    FEEDBACK = "feedback"
    HELP = "help"

    def __str__(self) -> str:
        return str(self.value)
