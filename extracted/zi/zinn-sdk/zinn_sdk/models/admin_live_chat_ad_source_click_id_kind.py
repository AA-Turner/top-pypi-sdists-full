from enum import StrEnum


class AdminLiveChatAdSourceClickIdKind(StrEnum):
    FBCLID = "fbclid"
    GBRAID = "gbraid"
    GCLID = "gclid"
    MSCLKID = "msclkid"
    TTCLID = "ttclid"
    VALUE_0 = ""
    WBRAID = "wbraid"

    def __str__(self) -> str:
        return str(self.value)
