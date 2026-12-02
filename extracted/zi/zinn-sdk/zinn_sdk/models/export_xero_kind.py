from enum import StrEnum


class ExportXeroKind(StrEnum):
    CREDIT_NOTES = "credit_notes"
    CRYPTO_SETTLEMENTS = "crypto_settlements"
    FEES = "fees"
    INVOICES = "invoices"

    def __str__(self) -> str:
        return str(self.value)
