from enum import StrEnum


class OriginLoadCacheBypassCause(StrEnum):
    GUEST_COOKIES = "guest_cookies"

    def __str__(self) -> str:
        return str(self.value)
