from enum import StrEnum


class PbsLibraryItemInputKind(StrEnum):
    PAGE = "page"
    SECTION = "section"
    STYLE = "style"

    def __str__(self) -> str:
        return str(self.value)
