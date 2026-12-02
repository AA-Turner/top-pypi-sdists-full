from enum import StrEnum


class DeleteBrandLogoPurpose(StrEnum):
    EMAIL = "email"
    FAVICON = "favicon"
    PANEL = "panel"

    def __str__(self) -> str:
        return str(self.value)
