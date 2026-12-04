from enum import StrEnum


class EmailMarketingConnectorLeadConsent(StrEnum):
    CONSENTED = "consented"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
