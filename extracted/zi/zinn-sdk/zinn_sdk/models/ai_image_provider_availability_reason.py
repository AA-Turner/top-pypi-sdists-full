from enum import StrEnum


class AiImageProviderAvailabilityReason(StrEnum):
    KEY_BROKEN = "key_broken"
    NO_KEY = "no_key"
    NO_MODEL = "no_model"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
