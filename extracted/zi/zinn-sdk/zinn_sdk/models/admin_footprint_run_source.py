from enum import StrEnum


class AdminFootprintRunSource(StrEnum):
    AUTO = "auto"
    MANUAL = "manual"
    PUBLIC = "public"

    def __str__(self) -> str:
        return str(self.value)
