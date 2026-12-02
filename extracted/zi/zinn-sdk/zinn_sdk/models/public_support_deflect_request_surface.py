from enum import StrEnum


class PublicSupportDeflectRequestSurface(StrEnum):
    CHAT = "chat"
    PLUGIN = "plugin"
    PUBLIC = "public"

    def __str__(self) -> str:
        return str(self.value)
