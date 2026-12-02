from enum import StrEnum


class ChatAgentAnswerRefusal(StrEnum):
    CREDENTIAL_PROBLEM = "credential_problem"
    PROVIDER_OUTAGE = "provider_outage"
    REFUSED = "refused"
    UNAVAILABLE = "unavailable"

    def __str__(self) -> str:
        return str(self.value)
