from enum import StrEnum


class PartnerSeoAutopilotOrderCreateSettlement(StrEnum):
    PARTNER = "partner"

    def __str__(self) -> str:
        return str(self.value)
