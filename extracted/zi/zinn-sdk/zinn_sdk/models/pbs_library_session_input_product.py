from enum import StrEnum


class PbsLibrarySessionInputProduct(StrEnum):
    PAGE_BUILDER_SANDWICH = "page-builder-sandwich"

    def __str__(self) -> str:
        return str(self.value)
