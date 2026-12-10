from enum import StrEnum


class MigrationAgentConversationMoveState(StrEnum):
    PUT_BACK = "put_back"
    STARTED = "started"
    STOPPED = "stopped"
    TALKING = "talking"

    def __str__(self) -> str:
        return str(self.value)
