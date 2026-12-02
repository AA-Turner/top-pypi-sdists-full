from enum import StrEnum


class AgencyInvoicePaymentWriteMethod(StrEnum):
    BANK_TRANSFER = "bank_transfer"
    CARD = "card"
    CASH = "cash"
    CHEQUE = "cheque"
    CRYPTO = "crypto"
    OTHER = "other"
    WALLET = "wallet"

    def __str__(self) -> str:
        return str(self.value)
