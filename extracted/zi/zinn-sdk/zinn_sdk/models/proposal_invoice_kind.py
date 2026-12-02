from enum import StrEnum


class ProposalInvoiceKind(StrEnum):
    AGENCY = "agency"
    DIRECT = "direct"

    def __str__(self) -> str:
        return str(self.value)
