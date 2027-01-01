from enum import StrEnum


class DefinitionKind(StrEnum):
    ENTITY = "entity"
    PROPERTY = "property"
    RELATION = "relation"

    def __str__(self) -> str:
        return str(self.value)
