from enum import StrEnum


class ZinnFixerLibraryItemRisk(StrEnum):
    RISKY = "risky"
    SAFE = "safe"

    def __str__(self) -> str:
        return str(self.value)
