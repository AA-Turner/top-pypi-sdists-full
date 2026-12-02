from enum import StrEnum


class AdsScoreRowUndoState(StrEnum):
    EXPIRED = "expired"
    FAILED = "failed"
    FREEZE = "freeze"
    NOT_UNDOABLE = "not_undoable"
    OWNER_LOCK = "owner_lock"
    PROPOSED = "proposed"
    STANDING = "standing"
    UNDOING = "undoing"
    UNDONE = "undone"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
