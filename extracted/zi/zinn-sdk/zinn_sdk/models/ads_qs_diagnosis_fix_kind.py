from enum import StrEnum


class AdsQsDiagnosisFixKind(StrEnum):
    AD_WITH_KEYWORD = "ad_with_keyword"
    MOVE_KEYWORD = "move_keyword"
    PAGE_SPEED = "page_speed"
    RSA_ASSETS = "rsa_assets"
    SPLIT_GROUP = "split_group"

    def __str__(self) -> str:
        return str(self.value)
