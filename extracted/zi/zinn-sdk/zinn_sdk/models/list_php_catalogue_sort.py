from enum import StrEnum


class ListPhpCatalogueSort(StrEnum):
    CREATED_AT = "created_at"
    VALUE_1 = "-created_at"
    VALUE_3 = "-version"
    VERSION = "version"

    def __str__(self) -> str:
        return str(self.value)
