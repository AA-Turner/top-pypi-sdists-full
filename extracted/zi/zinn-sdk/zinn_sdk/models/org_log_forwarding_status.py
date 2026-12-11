from enum import StrEnum


class OrgLogForwardingStatus(StrEnum):
    FAILING = "failing"
    OFF = "off"
    OK = "ok"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
