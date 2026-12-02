from enum import StrEnum


class IdeEditorEventCreateEvent(StrEnum):
    AI_APPLIED = "ai_applied"
    AI_CREATED = "ai_created"
    AI_DELETED = "ai_deleted"
    AI_EDITED = "ai_edited"
    AI_MOVED = "ai_moved"
    FILE_RESTORED = "file_restored"
    FILE_SAVED = "file_saved"
    TERMINAL_OPENED = "terminal_opened"

    def __str__(self) -> str:
        return str(self.value)
