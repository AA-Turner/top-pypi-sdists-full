from enum import StrEnum


class AdsHistorySeedKey(StrEnum):
    DEVICE_MODIFIERS = "device_modifiers"
    EXCLUDED_COUNTRIES = "excluded_countries"
    EXCLUDE_COUNTRIES = "exclude_countries"
    ROAS_TARGET_PCT = "roas_target_pct"
    START_COUNTRIES = "start_countries"
    TARGET_CPA = "target_cpa"
    TARGET_ROAS = "target_roas"

    def __str__(self) -> str:
        return str(self.value)
