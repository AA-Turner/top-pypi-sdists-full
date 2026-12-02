from enum import StrEnum


class PluginGuardHitState(StrEnum):
    DISMISSED = "dismissed"
    GONE = "gone"
    QUARANTINED = "quarantined"
    REFUSED = "refused"
    REPORTED = "reported"
    RESTORED = "restored"

    def __str__(self) -> str:
        return str(self.value)
