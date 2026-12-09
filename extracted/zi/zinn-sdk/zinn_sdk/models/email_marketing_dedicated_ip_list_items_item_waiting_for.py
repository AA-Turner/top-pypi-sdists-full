from enum import StrEnum


class EmailMarketingDedicatedIpListItemsItemWaitingFor(StrEnum):
    DOMAIN = "domain"
    PAYMENT = "payment"
    PROVISIONING = "provisioning"

    def __str__(self) -> str:
        return str(self.value)
