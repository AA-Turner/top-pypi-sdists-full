from enum import StrEnum


class AcceptAdsHistorySeedKey(StrEnum):
    EXCLUDED_COUNTRIES = "excluded_countries"
    ROAS_TARGET_PCT = "roas_target_pct"
    START_COUNTRIES = "start_countries"

    def __str__(self) -> str:
        return str(self.value)
