from enum import StrEnum


class AgentMemoryAddonRenewal(StrEnum):
    ACTIVE = "active"
    ENDED = "ended"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
