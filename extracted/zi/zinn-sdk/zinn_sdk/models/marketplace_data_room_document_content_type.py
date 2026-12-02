from enum import StrEnum


class MarketplaceDataRoomDocumentContentType(StrEnum):
    APPLICATIONPDF = "application/pdf"
    IMAGEJPEG = "image/jpeg"
    IMAGEPNG = "image/png"
    TEXTCSV = "text/csv"

    def __str__(self) -> str:
        return str(self.value)
