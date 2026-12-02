from enum import StrEnum


class SetAdsConversionSetupBodyConversionMethod(StrEnum):
    GA4 = "ga4"
    SERVER = "server"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
