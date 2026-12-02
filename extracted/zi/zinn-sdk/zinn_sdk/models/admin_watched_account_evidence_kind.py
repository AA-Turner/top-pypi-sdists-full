from enum import StrEnum


class AdminWatchedAccountEvidenceKind(StrEnum):
    BANNED_FINGERPRINT = "banned_fingerprint"
    BANNED_IP = "banned_ip"

    def __str__(self) -> str:
        return str(self.value)
