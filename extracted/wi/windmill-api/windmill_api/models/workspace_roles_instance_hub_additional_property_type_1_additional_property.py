from enum import Enum


class WorkspaceRolesInstanceHubAdditionalPropertyType1AdditionalProperty(str, Enum):
    NONE = "none"
    READ = "read"
    WRITE = "write"

    def __str__(self) -> str:
        return str(self.value)
