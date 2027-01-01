from enum import StrEnum

class SessionUserKind(StrEnum):
    SESSION_USER_KIND_FORGE = "forge"
    SESSION_USER_KIND_PASSKEY = "passkey"

    def __str__(self) -> str:
        return str(self.value)
