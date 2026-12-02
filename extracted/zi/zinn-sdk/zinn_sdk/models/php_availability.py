from enum import StrEnum


class PhpAvailability(StrEnum):
    INSTALLED = "installed"
    NOT_INSTALLED = "not_installed"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
