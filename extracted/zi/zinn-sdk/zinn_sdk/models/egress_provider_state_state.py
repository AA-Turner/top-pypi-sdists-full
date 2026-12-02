from enum import StrEnum


class EgressProviderStateState(StrEnum):
    AUTH_REJECTED = "auth_rejected"
    FAILED = "failed"
    NEVER = "never"
    NOT_CONFIGURED = "not_configured"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
