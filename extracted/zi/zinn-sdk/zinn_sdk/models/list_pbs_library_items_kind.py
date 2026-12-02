from enum import StrEnum


class ListPbsLibraryItemsKind(StrEnum):
    PAGE = "page"
    SECTION = "section"
    STYLE = "style"

    def __str__(self) -> str:
        return str(self.value)
