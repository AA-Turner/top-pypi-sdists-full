from enum import StrEnum


class MarketplaceDocumentExpiryBasis(StrEnum):
    DOCUMENT_DATE = "document_date"
    FIXED_WINDOW = "fixed_window"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
