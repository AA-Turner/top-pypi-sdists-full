from enum import StrEnum


class SiteOptinStateChangedVia(StrEnum):
    ADMIN = "admin"
    CUSTOMER = "customer"
    SUPPORT_AI = "support_ai"
    SYSTEM = "system"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
