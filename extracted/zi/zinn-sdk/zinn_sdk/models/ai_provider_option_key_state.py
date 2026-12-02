from enum import StrEnum


class AiProviderOptionKeyState(StrEnum):
    BROKEN = "broken"
    NONE = "none"
    UNTESTED = "untested"
    WORKING = "working"

    def __str__(self) -> str:
        return str(self.value)
