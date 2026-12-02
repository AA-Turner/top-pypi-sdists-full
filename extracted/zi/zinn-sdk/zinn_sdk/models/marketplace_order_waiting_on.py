from enum import StrEnum


class MarketplaceOrderWaitingOn(StrEnum):
    ACCEPTANCE = "acceptance"
    DELIVERY = "delivery"
    DISPUTE = "dispute"
    HANDOVER = "handover"
    NOTHING = "nothing"
    REQUIREMENTS = "requirements"
    REVISION = "revision"

    def __str__(self) -> str:
        return str(self.value)
