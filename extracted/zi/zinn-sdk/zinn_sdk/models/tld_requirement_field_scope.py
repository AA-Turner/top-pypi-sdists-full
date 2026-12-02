from enum import StrEnum


class TldRequirementFieldScope(StrEnum):
    DOMAIN = "domain"
    OWNER = "owner"
    OWNER_EXT = "owner_ext"

    def __str__(self) -> str:
        return str(self.value)
