from enum import StrEnum


class TaxServiceClassRowSubjectType(StrEnum):
    EXTRA = "extra"
    LINE_KIND = "line_kind"
    LISTING_TYPE = "listing_type"
    PRODUCT_LINE = "product_line"

    def __str__(self) -> str:
        return str(self.value)
