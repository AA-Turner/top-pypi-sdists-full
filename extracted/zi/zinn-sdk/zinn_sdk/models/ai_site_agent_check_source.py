from enum import StrEnum


class AiSiteAgentCheckSource(StrEnum):
    SELF_SERVE = "self_serve"
    STAFF = "staff"
    TICKET = "ticket"

    def __str__(self) -> str:
        return str(self.value)
