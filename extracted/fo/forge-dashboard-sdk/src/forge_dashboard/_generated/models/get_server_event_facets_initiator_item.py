from enum import StrEnum

class GetServerEventFacetsInitiatorItem(StrEnum):
    AUTO_MERGE = "auto_merge"
    AUTO_UPDATE_BRANCH = "auto_update_branch"
    MERGE_STACK = "merge_stack"
    NONE = "none"
    QUEUED_ACTION = "queued_action"
    USER = "user"

    def __str__(self) -> str:
        return str(self.value)
