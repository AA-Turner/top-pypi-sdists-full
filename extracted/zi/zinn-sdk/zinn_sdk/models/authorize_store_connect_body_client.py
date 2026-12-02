from enum import StrEnum


class AuthorizeStoreConnectBodyClient(StrEnum):
    ZINN_CAMPAIGNS = "zinn-campaigns"
    ZINN_ORDER_UPDATES = "zinn-order-updates"

    def __str__(self) -> str:
        return str(self.value)
