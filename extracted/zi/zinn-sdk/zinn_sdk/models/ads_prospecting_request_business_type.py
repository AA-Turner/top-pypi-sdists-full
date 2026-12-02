from enum import StrEnum


class AdsProspectingRequestBusinessType(StrEnum):
    B2B = "b2b"
    ECOMMERCE = "ecommerce"
    FREEMIUM = "freemium"
    FREE_TRIAL = "free_trial"
    LEAD_GEN = "lead_gen"
    LOCAL = "local"

    def __str__(self) -> str:
        return str(self.value)
