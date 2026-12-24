from enum import StrEnum


class ContainerAbuseStateKind(StrEnum):
    FRAUD = "fraud"
    NONE = "none"
    TUNNEL = "tunnel"

    def __str__(self) -> str:
        return str(self.value)
