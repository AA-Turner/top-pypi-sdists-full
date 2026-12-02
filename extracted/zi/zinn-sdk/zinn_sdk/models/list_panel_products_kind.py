from enum import StrEnum


class ListPanelProductsKind(StrEnum):
    EDITION = "edition"
    EXTENSION = "extension"

    def __str__(self) -> str:
        return str(self.value)
