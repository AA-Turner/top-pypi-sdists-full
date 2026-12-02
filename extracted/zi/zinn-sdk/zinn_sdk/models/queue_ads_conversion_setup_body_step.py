from enum import StrEnum


class QueueAdsConversionSetupBodyStep(StrEnum):
    GA4_IMPORT = "ga4_import"
    UPLOAD_ACTION = "upload_action"

    def __str__(self) -> str:
        return str(self.value)
