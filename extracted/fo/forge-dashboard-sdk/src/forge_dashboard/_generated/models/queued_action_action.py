from enum import StrEnum

class QueuedActionAction(StrEnum):
    BOT_REBASE = "bot_rebase"
    UPDATE_BRANCH = "update_branch"

    def __str__(self) -> str:
        return str(self.value)
