from enum import StrEnum


class PbsLibraryItemKind(StrEnum):
    PAGE = "page"
    SECTION = "section"
    STYLE = "style"

    def __str__(self) -> str:
        return str(self.value)
