from enum import StrEnum


class ResellerServicePackageOptionDirection(StrEnum):
    DOWNGRADE = "downgrade"
    SAME = "same"
    UPGRADE = "upgrade"

    def __str__(self) -> str:
        return str(self.value)
