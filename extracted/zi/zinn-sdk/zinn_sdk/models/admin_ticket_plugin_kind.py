from enum import StrEnum


class AdminTicketPluginKind(StrEnum):
    BUG = "bug"
    FEATURE_REQUEST = "feature_request"
    FEEDBACK = "feedback"
    HELP = "help"
    SHOWCASE = "showcase"

    def __str__(self) -> str:
        return str(self.value)
