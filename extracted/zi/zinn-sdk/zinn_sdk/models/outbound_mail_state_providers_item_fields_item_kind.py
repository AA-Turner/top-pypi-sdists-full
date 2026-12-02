from enum import StrEnum


class OutboundMailStateProvidersItemFieldsItemKind(StrEnum):
    BOOL = "bool"
    CHOICE = "choice"
    PORT = "port"
    TEXT = "text"

    def __str__(self) -> str:
        return str(self.value)
