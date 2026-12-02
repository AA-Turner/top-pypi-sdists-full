from enum import StrEnum


class PhpVersionStatus(StrEnum):
    ACTIVE = "active"
    EOL = "eol"
    HARDENED_LEGACY = "hardened_legacy"

    def __str__(self) -> str:
        return str(self.value)
