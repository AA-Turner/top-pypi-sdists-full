from enum import StrEnum


class AdsProductSourceVendor(StrEnum):
    POSTHOG = "posthog"

    def __str__(self) -> str:
        return str(self.value)
