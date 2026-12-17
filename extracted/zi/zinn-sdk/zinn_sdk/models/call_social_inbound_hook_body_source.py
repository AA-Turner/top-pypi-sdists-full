from enum import StrEnum


class CallSocialInboundHookBodySource(StrEnum):
    API = "api"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
