from enum import StrEnum


class ExtraTierChangeKind(StrEnum):
    DOWNGRADE = "downgrade"
    UPGRADE = "upgrade"

    def __str__(self) -> str:
        return str(self.value)
