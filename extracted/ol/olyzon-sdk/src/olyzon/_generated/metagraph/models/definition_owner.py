from enum import StrEnum


class DefinitionOwner(StrEnum):
    OLYZON = "olyzon"
    WORKSPACE = "workspace"

    def __str__(self) -> str:
        return str(self.value)
