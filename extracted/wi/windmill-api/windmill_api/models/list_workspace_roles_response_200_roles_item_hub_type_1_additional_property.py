from enum import Enum


class ListWorkspaceRolesResponse200RolesItemHubType1AdditionalProperty(str, Enum):
    NONE = "none"
    READ = "read"
    WRITE = "write"

    def __str__(self) -> str:
        return str(self.value)
