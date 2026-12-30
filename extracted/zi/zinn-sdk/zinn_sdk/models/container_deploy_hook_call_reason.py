from enum import StrEnum


class ContainerDeployHookCallReason(StrEnum):
    ALREADY_QUEUED = "already_queued"
    OK = "ok"
    OTHER_BRANCH = "other_branch"

    def __str__(self) -> str:
        return str(self.value)
