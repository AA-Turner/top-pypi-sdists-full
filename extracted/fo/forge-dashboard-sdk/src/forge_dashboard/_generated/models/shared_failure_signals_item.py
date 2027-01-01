from enum import StrEnum

class SharedFailureSignalsItem(StrEnum):
    DEADLINE = "deadline"
    DNS = "dns"
    RESOURCES = "resources"
    TIMEOUT = "timeout"

    def __str__(self) -> str:
        return str(self.value)
