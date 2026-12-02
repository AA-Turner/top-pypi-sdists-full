from enum import StrEnum


class AgentSuspendReason(StrEnum):
    CUSTOMER = "customer"
    ENDED = "ended"
    STAFF = "staff"
    STANDING = "standing"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
