from enum import StrEnum


class SurfaceDeliveryRule(StrEnum):
    DERIVED = "derived"
    NO_CONSUMER = "no_consumer"
    PER_LOCALE_THRESHOLD = "per_locale_threshold"
    PER_STRING = "per_string"

    def __str__(self) -> str:
        return str(self.value)
