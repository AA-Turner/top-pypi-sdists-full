from enum import StrEnum


class ComputeServerClusterRole(StrEnum):
    AGENT = "agent"
    SERVER = "server"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
