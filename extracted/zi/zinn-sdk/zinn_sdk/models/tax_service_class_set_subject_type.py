from enum import StrEnum


class TaxServiceClassSetSubjectType(StrEnum):
    EXTRA = "extra"
    LINE_KIND = "line_kind"
    PRODUCT_LINE = "product_line"

    def __str__(self) -> str:
        return str(self.value)
