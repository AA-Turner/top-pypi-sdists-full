from enum import StrEnum


class OwnPluginUpdateMode(StrEnum):
    FULL = "full"
    QUICK = "quick"

    def __str__(self) -> str:
        return str(self.value)
