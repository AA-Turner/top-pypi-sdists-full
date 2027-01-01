from enum import StrEnum


class SandboxUnavailableError(StrEnum):
    SANDBOX_UNAVAILABLE = "sandbox_unavailable"

    def __str__(self) -> str:
        return str(self.value)
