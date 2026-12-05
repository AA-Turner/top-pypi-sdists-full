from enum import Enum


class ListMcpWorkspaceAccessResponse200ItemAccess(str, Enum):
    BUILD_AND_RUN = "build_and_run"
    OFF = "off"
    READ_AND_RUN = "read_and_run"
    READ_ONLY = "read_only"
    RUNNABLES = "runnables"
    RUN_AND_EDIT = "run_and_edit"

    def __str__(self) -> str:
        return str(self.value)
