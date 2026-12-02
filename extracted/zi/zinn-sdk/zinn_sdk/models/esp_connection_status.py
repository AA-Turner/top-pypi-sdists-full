from enum import StrEnum


class EspConnectionStatus(StrEnum):
    NOT_CONNECTED = "not_connected"
    PLATFORM = "platform"
    PLATFORM_KEY_MISSING = "platform_key_missing"
    REJECTED = "rejected"
    UNVERIFIED = "unverified"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
