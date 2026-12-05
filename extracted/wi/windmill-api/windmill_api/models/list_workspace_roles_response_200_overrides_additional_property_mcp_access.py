from enum import Enum


class ListWorkspaceRolesResponse200OverridesAdditionalPropertyMcpAccess(str, Enum):
    FOLLOW_ROLE = "follow_role"
    OFF = "off"
    READ_ONLY = "read_only"
    READ_RUN = "read_run"
    RUNNABLES = "runnables"

    def __str__(self) -> str:
        return str(self.value)
