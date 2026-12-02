from enum import StrEnum


class AdsBusinessType(StrEnum):
    B2B = "b2b"
    ECOMMERCE = "ecommerce"
    FREEMIUM = "freemium"
    FREE_TRIAL = "free_trial"
    LEAD_GEN = "lead_gen"
    LOCAL = "local"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
